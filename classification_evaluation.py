
"""BIM IQ preliminary issue classification evaluation."""

import json
import hashlib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score
)

from search import ROOT
from semantic_search import MODEL_NAME
from comment_intelligence import classify_comments

dataset = (
    ROOT / "documentation" / "validation"
    / "classification_dev_tests.csv"
)

df = pd.read_csv(dataset)

assert len(df) == 36
assert df.comment_id.is_unique

print("BIM IQ CLASSIFICATION EVALUATION")
print("Test comments:", len(df))
print("Model:", MODEL_NAME)

inputs = df[[
    "comment_id", "project_id", "review_id",
    "asset_id", "comment_text", "category"
]].copy()

predictions = classify_comments(
    inputs,
    threshold=0.45,
    margin=0.05
)

assert len(predictions) == len(df)

results = df.merge(
    predictions[[
        "original_ids",
        "suggested_issue",
        "similarity",
        "score_margin",
        "review_status"
    ]],
    left_on="comment_id",
    right_on="original_ids",
    validate="one_to_one"
)

assert len(results) == len(df)

results["correct"] = (
    results.gold_issue == results.suggested_issue
)

gold = results.gold_issue
predicted = results.suggested_issue

labels = sorted(set(gold) | set(predicted))

accuracy = accuracy_score(gold, predicted)

macro_f1 = f1_score(
    gold, predicted,
    average="macro",
    zero_division=0
)

report = classification_report(
    gold, predicted,
    labels=labels,
    output_dict=True,
    zero_division=0
)

matrix = pd.DataFrame(
    confusion_matrix(gold, predicted, labels=labels),
    index=labels,
    columns=labels
)

matrix.index.name = "Actual issue"

uncertain = gold == "Unclassified"
known = ~uncertain
manual = predicted == "Unclassified"

correct_manual = int((uncertain & manual).sum())
false_accept = int((uncertain & ~manual).sum())
false_abstain = int((known & manual).sum())

summary = {
    "evaluation_type": "Preliminary synthetic development evaluation",
    "model": MODEL_NAME,
    "total_comments": len(results),
    "correct_predictions": int(results.correct.sum()),
    "incorrect_predictions": int((~results.correct).sum()),
    "accuracy_percent": round(accuracy * 100, 2),
    "macro_f1_percent": round(macro_f1 * 100, 2),
    "known_issue_accuracy_percent": round(
        results.loc[known, "correct"].mean() * 100, 2
    ),
    "manual_review_cases": int(uncertain.sum()),
    "correct_manual_review_flags": correct_manual,
    "false_acceptances": false_accept,
    "known_issues_sent_to_manual_review": false_abstain,
    "manual_review_recall_percent": round(
        100 * correct_manual / int(uncertain.sum()), 2
    ),
    "threshold": 0.45,
    "margin": 0.05,
    "dataset_sha256": hashlib.sha256(
        dataset.read_bytes()
    ).hexdigest(),
    "classifier_sha256": hashlib.sha256(
        (ROOT / "comment_intelligence.py").read_bytes()
    ).hexdigest(),
    "limitations": [
        "Synthetic candidate reference labels",
        "Broad input categories supplied in advance",
        "Not independently expert validated",
        "Not a final held-out benchmark"
    ]
}

out = ROOT / "documentation" / "evaluation_results"
out.mkdir(exist_ok=True)

results.to_csv(
    out / "classification_results.csv",
    index=False
)

pd.DataFrame(report).transpose().to_csv(
    out / "classification_metrics.csv"
)

matrix.to_csv(
    out / "classification_confusion_matrix.csv"
)

(out / "classification_summary.json").write_text(
    json.dumps(summary, indent=2)
)

print("\n=== INDIVIDUAL PREDICTIONS ===")
print(results[[
    "comment_id", "gold_issue", "suggested_issue",
    "similarity", "score_margin", "correct"
]].to_string(index=False))

print("\n=== CLASSIFICATION REPORT ===")
print(classification_report(
    gold, predicted,
    labels=labels,
    zero_division=0
))

print("\n=== INCORRECT CLASSIFICATIONS ===")
print(results.loc[~results.correct, [
    "comment_id", "comment_text",
    "gold_issue", "suggested_issue",
    "similarity", "score_margin"
]].to_string(index=False))

print("\n=== CLASSIFICATION SUMMARY ===")
print(json.dumps(summary, indent=2))

print("\nResults saved to:", out)
print("BIM IQ CLASSIFICATION EVALUATION COMPLETE")
