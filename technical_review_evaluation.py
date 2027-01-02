
"""Reproducible Phase II technical review development benchmark."""

import hashlib
import json
import platform
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from search import load, search
from semantic_search import semantic_search
from applicability import assess_applicability
from decision_traceability import corpus_fingerprint

ROOT = Path(__file__).resolve().parent
DATASET = ROOT / "documentation/validation/technical_review_dev_tests.csv"
OUTPUT = ROOT / "documentation/evaluation_results"


def main():
    tests = pd.read_csv(DATASET).fillna("")
    register, clauses, warnings, pages = load()

    fingerprint = corpus_fingerprint(
        register, clauses, pages, warnings
    )

    assert len(tests) == 8
    assert tests.test_id.is_unique
    assert len(clauses) == 117
    assert len(pages) == 33
    assert not warnings

    assert fingerprint == (
        "c236731d780f647094a36d589f6ae394d"
        "751c6311a6d208272f6762f147fecd8"
    ), "Corpus differs from verified development baseline"

    revisions = sorted({
        c["document_id"] + " " + c["revision"]
        for c in clauses
    })

    results = []
    evidence = []

    for _, test in tests.iterrows():
        question = test.question
        answerable = test.expected_outcome == "Existing rule"

        if answerable:
            assert any(
                c["document_id"] == test.expected_document
                and c["revision"] == test.expected_revision
                and int(c["page"]) == int(test.expected_page)
                and c["clause"].split()[0] == str(test.expected_clause)
                and c["status"] == "Active"
                for c in clauses
            ), "Expected active clause not found"

        for method in ["Keyword", "Semantic"]:
            started = time.perf_counter()

            if method == "Keyword":
                status, hits, candidates = search(
                    question, clauses
                )
            else:
                candidates = semantic_search(
                    question, clauses, top_k=3
                )
                status = (
                    "Candidate evidence only"
                    if candidates else "No candidate evidence"
                )

            elapsed = time.perf_counter() - started
            candidates = candidates[:3]

            page_hit = False
            clause_hit = False
            ranked = []
            blocked_count = 0

            for rank, (score, source) in enumerate(
                candidates, start=1
            ):
                assessment = assess_applicability(
                    source, test.architectural_context
                )

                blocked = assessment["applicability"] in (
                    "Excluded", "Out of scope"
                )
                blocked_count += int(blocked)

                matching_page = (
                    answerable
                    and source["document_id"] == test.expected_document
                    and source["revision"] == test.expected_revision
                    and int(source["page"]) == int(test.expected_page)
                    and assessment["status"] == "Active"
                    and not blocked
                )

                matching_clause = (
                    matching_page
                    and source["clause"].split()[0]
                    == str(test.expected_clause)
                )

                page_hit = page_hit or matching_page
                clause_hit = clause_hit or matching_clause

                item = {
                    "rank": rank,
                    "score": float(score),
                    "document_id": source["document_id"],
                    "revision": source["revision"],
                    "page": int(source["page"]),
                    "clause": source["clause"],
                    "excerpt": source["excerpt"],
                    **assessment
                }

                ranked.append(item)

                evidence.append({
                    "test_id": test.test_id,
                    "question": question,
                    "method": method,
                    **item,
                    "reviewer_evidence_role": "",
                    "reviewer_notes": ""
                })

            results.append({
                **test.to_dict(),
                "method": method,
                "retrieval_status": status,
                "page_hit_at_3": page_hit if answerable else None,
                "clause_hit_at_3": clause_hit if answerable else None,
                "explicit_abstention": status in (
                    "No usable source", "No candidate evidence"
                ),
                "candidate_only": status == "Candidate evidence only",
                "candidate_count": len(candidates),
                "out_of_scope_or_excluded": blocked_count,
                "elapsed_seconds": round(elapsed, 6),
                "corpus_hash": fingerprint,
                "searched_revisions": json.dumps(revisions),
                "ranked_candidates": json.dumps(
                    ranked, ensure_ascii=False
                ),
                "reviewer_outcome": "",
                "reviewer_rationale": ""
            })

            print(
                test.test_id, "|", method, "|", status,
                "| Page hit:", page_hit if answerable else "N/A",
                "| Clause hit:", clause_hit if answerable else "N/A"
            )

    result_df = pd.DataFrame(results)
    evidence_df = pd.DataFrame(evidence)

    assert len(result_df) == 16
    assert len(evidence_df) <= 48

    summary = []

    for method in ["Keyword", "Semantic"]:
        subset = result_df[result_df.method == method]

        supported = subset[
            subset.expected_outcome == "Existing rule"
        ]

        unsupported = subset[
            subset.expected_outcome == "Insufficient evidence"
        ]

        summary.append({
            "method": method,
            "total_questions": len(subset),
            "answerable_questions": len(supported),
            "page_hits_at_3": int(supported.page_hit_at_3.sum()),
            "clause_hits_at_3": int(supported.clause_hit_at_3.sum()),
            "page_recall_at_3": float(supported.page_hit_at_3.mean()),
            "clause_recall_at_3": float(supported.clause_hit_at_3.mean()),
            "unsupported_questions": len(unsupported),
            "unsupported_explicit_abstentions": int(
                unsupported.explicit_abstention.sum()
            ),
            "unsupported_candidate_only": int(
                unsupported.candidate_only.sum()
            ),
            "independent_reviewer_assessments": 0
        })

    summary_df = pd.DataFrame(summary)

    metadata = {
        "evaluation": "Phase II technical review development benchmark",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "python_version": platform.python_version(),
        "dataset_sha256": hashlib.sha256(
            DATASET.read_bytes()
        ).hexdigest(),
        "corpus_hash": fingerprint,
        "searched_revisions": revisions,
        "processed_pages": len(pages),
        "searchable_pages": sum(
            p["clause_count"] > 0 for p in pages
        ),
        "knowledge_clauses": len(clauses),
        "coverage_warnings": warnings,
        "top_k": 3,
        "limitations": [
            "Development questions, not independent held-out tests.",
            "Expected references are development labels.",
            "Retrieval hits do not establish answer correctness.",
            "Semantic candidate-only status is not abstention.",
            "Applicability rules do not establish clause relevance.",
            "No independent architectural reviewer assessment.",
            "Timing may include model loading and index construction."
        ]
    }

    OUTPUT.mkdir(parents=True, exist_ok=True)

    result_df.to_csv(
        OUTPUT / "technical_review_results.csv", index=False
    )
    evidence_df.to_csv(
        OUTPUT / "technical_review_ranked_evidence.csv", index=False
    )
    summary_df.to_csv(
        OUTPUT / "technical_review_summary.csv", index=False
    )

    (OUTPUT / "technical_review_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    print("\n=== TECHNICAL REVIEW SUMMARY ===")
    print(summary_df.to_string(index=False))

    print("\nPASS: Original corpus fingerprint verified")
    print("PASS: Both retrieval methods evaluated")
    print("PASS: Sixteen retrieval evaluations")
    print("Ranked evidence records:", len(evidence_df))
    print("PASS: Four evaluation output files generated")
    print("=== TECHNICAL REVIEW EVALUATION COMPLETE ===")


if __name__ == "__main__":
    main()
