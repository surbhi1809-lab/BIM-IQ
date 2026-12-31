
"""BIM IQ preliminary Phase II retrieval evaluation."""

import csv
import json
import hashlib
import time
from pathlib import Path
import pandas as pd

from search import ROOT, load, search
from semantic_search import semantic_search, MODEL_NAME

folder = ROOT / "documentation" / "validation"
dataset = folder / "candidate_retrieval_tests.csv"

register, clauses, warnings, pages = load()

with dataset.open(encoding="utf-8") as f:
    questions = list(csv.DictReader(f))

def page_match(row, clause):
    return (
        clause["document_id"] == row["gold_document"]
        and clause["revision"] == row["gold_revision"]
        and clause["page"] == int(row["gold_page"])
    )

def clause_match(row, clause):
    return (
        page_match(row, clause)
        and clause["clause"].split()[0] == row["gold_clause"]
    )

def reference(score, clause):
    return {
        "document": clause["document_id"],
        "revision": clause["revision"],
        "page": clause["page"],
        "clause": clause["clause"],
        "score": round(float(score), 4),
        "excerpt": clause["excerpt"]
    }

records = []

print("BIM IQ PHASE II EVALUATION")
print("Preliminary candidate dataset")
print("Indexed pages:", len(pages))
print("Indexed clauses:", len(clauses))
print("Questions:", len(questions))
print("Extraction warnings:", warnings)

for row in questions:
    answerable = row["answerability"] == "Answerable"

    if answerable:
        assert any(
            clause_match(row, c) for c in clauses
        ), f"Invalid reference: {row['id']}"

    for method in ["Keyword", "Semantic"]:
        start = time.perf_counter()

        if method == "Keyword":
            status, hits, ranked = search(
                row["question"], clauses
            )
        else:
            ranked = semantic_search(
                row["question"], clauses
            )
            status = "Candidate evidence only"

        elapsed = time.perf_counter() - start

        page_hit = (
            any(page_match(row, c) for _, c in ranked)
            if answerable else None
        )

        clause_hit = (
            any(clause_match(row, c) for _, c in ranked)
            if answerable else None
        )

        records.append({
            "id": row["id"],
            "question": row["question"],
            "answerability": row["answerability"],
            "method": method,
            "gold_document": row["gold_document"],
            "gold_revision": row["gold_revision"],
            "gold_page": row["gold_page"],
            "gold_clause": row["gold_clause"],
            "expected_answer": row["expected_answer"],
            "status": status,
            "page_hit_at_3": page_hit,
            "clause_hit_at_3": clause_hit,
            "top_results": json.dumps([
                reference(score, c)
                for score, c in ranked
            ]),
            "elapsed_seconds": round(elapsed, 4),
            "manual_relevance_review": "",
            "reviewer": ""
        })

        print(
            row["id"], method,
            "Page hit:", page_hit,
            "Clause hit:", clause_hit
        )

results = pd.DataFrame(records)
summary = []

for method in ["Keyword", "Semantic"]:
    subset = results[
        (results.method == method)
        & (results.answerability == "Answerable")
    ]

    total = len(subset)
    page_hits = int(subset.page_hit_at_3.sum())
    clause_hits = int(subset.clause_hit_at_3.sum())

    summary.append({
        "method": method,
        "answerable_questions": total,
        "page_hits": page_hits,
        "page_recall_at_3_percent":
            round(100 * page_hits / total, 2),
        "clause_hits": clause_hits,
        "clause_recall_at_3_percent":
            round(100 * clause_hits / total, 2)
    })

out = ROOT / "documentation" / "evaluation_results"
out.mkdir(exist_ok=True)

results.to_csv(
    out / "retrieval_results.csv", index=False
)

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    out / "retrieval_summary.csv", index=False
)

metadata = {
    "evaluation_type": "Preliminary candidate evaluation",
    "semantic_model": MODEL_NAME,
    "dataset_sha256": hashlib.sha256(
        dataset.read_bytes()
    ).hexdigest(),
    "indexed_pages": len(pages),
    "indexed_clauses": len(clauses),
    "source_hashes": {
        r["filename"]: hashlib.sha256(
            (ROOT / "standards" / r["filename"]).read_bytes()
        ).hexdigest()
        for r in register if r["status"] == "Active"
    },
    "limitations": [
        "Candidate labels require independent review",
        "Answerable questions concentrate on DOR-001",
        "Semantic retrieval has no automatic abstention rule",
        "Recall is not answer correctness",
        "No automatic knowledge gap decisions"
    ]
}

(out / "evaluation_metadata.json").write_text(
    json.dumps(metadata, indent=2)
)

print("\n=== RETRIEVAL PERFORMANCE ===")
print(summary_df.to_string(index=False))

print("\n=== UNANSWERABLE QUESTIONS ===")
print(results[
    results.answerability == "Unanswerable"
][["id", "method", "status"]].to_string(index=False))

print("\nResults saved to:", out)
print("BIM IQ RETRIEVAL EVALUATION COMPLETE")
