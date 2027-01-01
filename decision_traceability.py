"""Reproducible knowledge and retrieval snapshots."""
import hashlib
import json
from datetime import datetime, timezone


def canonical_json(value):
    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
        allow_nan=False
    )


def corpus_fingerprint(register, clauses, pages, warnings):
    payload = {
        "schema_version": 1,
        "register": register,
        "clauses": clauses,
        "pages": pages,
        "warnings": warnings
    }

    return hashlib.sha256(
        canonical_json(payload).encode("utf-8")
    ).hexdigest()


def build_snapshot(
    query, method, status, context,
    register, clauses, pages, warnings, candidates
):
    if not query.strip():
        raise ValueError("Search question is required")

    revisions = sorted({
        c["document_id"] + " " + c["revision"]
        for c in clauses
    })

    ranked = []

    for rank, (score, source) in enumerate(
        candidates, start=1
    ):
        ranked.append({
            "rank": rank,
            "score": float(score),
            "document_id": source["document_id"],
            "revision": source["revision"],
            "page": source["page"],
            "clause": source["clause"],
            "excerpt": source["excerpt"],
            "status": source.get("status", "Unknown"),
            "scope": source.get("scope", "Unknown")
        })

    return {
        "schema_version": 1,
        "captured_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "query": query,
        "retrieval_method": method,
        "retrieval_status": status,
        "architectural_context": context,
        "corpus_hash": corpus_fingerprint(
            register, clauses, pages, warnings
        ),
        "searched_revisions": revisions,
        "processed_pages": len(pages),
        "searchable_pages": sum(
            p["clause_count"] > 0 for p in pages
        ),
        "knowledge_clauses": len(clauses),
        "coverage_warnings": list(warnings),
        "ranked_candidates": ranked
    }
