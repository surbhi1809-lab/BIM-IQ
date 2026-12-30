"""Experimental AI-assisted architectural comment grouping."""

import pandas as pd
from semantic_search import get_model
from workflow import group_comments

ISSUES = {
    "Door tagging": {
        "Missing door identification":
            "Door tag missing or door identification absent from plan.",
        "Door schedule mismatch":
            "Door identifier does not match the door schedule.",
        "Duplicate door identification":
            "Duplicate or repeated door identification tag.",
        "Retained door tagging convention":
            "Clarify tagging convention or prefix for retained existing doors."
    },
    "Room tagging": {
        "Missing room number":
            "Room number missing from room tag.",
        "Missing room name":
            "Room name not shown on architectural plan."
    }
}

def classify_comments(df, threshold=0.45, margin=0.05):
    rows = group_comments(df).copy()
    model = get_model()

    labels = []
    scores = []
    margins = []
    statuses = []

    for _, row in rows.iterrows():
        options = ISSUES.get(row["category"], {})

        if not options:
            labels.append("Unclassified")
            scores.append(0.0)
            margins.append(0.0)
            statuses.append("Manual review required")
            continue

        names = list(options)
        texts = [row["comment_text"]] + list(options.values())

        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False
        )

        similarity = vectors[1:] @ vectors[0]
        ranked = similarity.argsort()[::-1]

        best = int(ranked[0])
        score = float(similarity[best])
        difference = (
            score - float(similarity[ranked[1]])
            if len(ranked) > 1 else 1.0
        )

        accepted = score >= threshold and difference >= margin

        labels.append(names[best] if accepted else "Unclassified")
        scores.append(round(score, 3))
        margins.append(round(difference, 3))
        statuses.append(
            "AI suggestion - verify"
            if accepted else "Manual review required"
        )

    rows["suggested_issue"] = labels
    rows["similarity"] = scores
    rows["score_margin"] = margins
    rows["review_status"] = statuses

    return rows


if __name__ == "__main__":
    df = pd.read_csv("data/review_comments.csv")
    result = classify_comments(df)

    print("\nBIM IQ COMMENT INTELLIGENCE")
    print("Original comments:", len(df))
    print("Distinct issue rows:", len(result))

    print("\nAI-SUGGESTED GROUPS")
    print(result["suggested_issue"].value_counts().to_string())

    print("\nDETAILED CLASSIFICATION")
    print(result[[
        "original_ids",
        "comment_text",
        "suggested_issue",
        "similarity",
        "score_margin",
        "review_status"
    ]].to_string(index=False))

    print("\nCOMMENT INTELLIGENCE TEST COMPLETE")
