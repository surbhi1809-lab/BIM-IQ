"""Reproducible synthetic evidence safeguard tests.

Run: python validate_evidence_safeguards.py

Original standards and saved decisions are not modified.
"""
import csv
import shutil
import tempfile
from pathlib import Path

import fitz
import search
from semantic_search import semantic_search
from applicability import assess_applicability
from conflict_detection import detect_conflicts


def run():
    original_root = search.ROOT
    register, baseline, warnings, pages = search.load()

    assert len(baseline) == 117
    assert len(pages) == 33
    assert not warnings

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        shutil.copytree(
            original_root / "data", root / "data"
        )
        shutil.copytree(
            original_root / "standards", root / "standards"
        )

        fixtures = [
            ("DOR-001", "R00", "Obsolete",
             "Door tags may be duplicated across openings."),
            ("TEST-001", "R01", "Active",
             "New door tags must use prefix D."),
            ("TEST-002", "R01", "Active",
             "New door tags must use prefix N.")
        ]

        rows = list(register)

        for doc_id, rev, status, requirement in fixtures:
            filename = f"{doc_id}_{rev}.pdf"

            with fitz.open() as doc:
                page = doc.new_page()
                page.insert_text(
                    (72, 72), "SYNTHETIC VALIDATION FIXTURE"
                )
                page.insert_text(
                    (72, 110), "1.1 Door tagging"
                )
                page.insert_text((72, 140), requirement)
                doc.save(root / "standards" / filename)

            rows.append({
                "document_id": doc_id,
                "title": "Synthetic validation fixture",
                "revision": rev,
                "status": status,
                "scope": "New architectural doors",
                "filename": filename,
                "pages": "1",
                "permission": "Synthetic testing only"
            })

        with (root / "data/source_register.csv").open(
            "w", newline="", encoding="utf-8"
        ) as f:
            writer = csv.DictWriter(
                f, fieldnames=list(register[0])
            )
            writer.writeheader()
            writer.writerows(rows)

        try:
            search.ROOT = root
            r, clauses, warnings, pages = search.load()

            assert len(clauses) == 119
            assert len(pages) == 35
            assert not warnings

            assert any(
                x["document_id"] == "DOR-001"
                and x["revision"] == "R00"
                for x in r
            )

            assert not any(
                x["revision"] == "R00" for x in clauses
            )

            print("PASS: Obsolete revision excluded")

            door = next(
                c for c in clauses
                if c["document_id"] == "DOR-001"
                and c["clause"].startswith("3.4 ")
            )

            assert assess_applicability(
                door, "New doors"
            )["applicability"] == "Scope matches"

            assert assess_applicability(
                door, "Retained doors"
            )["applicability"] == "Out of scope"

            print("PASS: New-door applicability")
            print("PASS: Retained-door scope exclusion")

            question = "What prefix must new door tags use?"

            status, hits, keyword = search.search(
                question, clauses
            )

            semantic = semantic_search(question, clauses)

            expected = {"TEST-001", "TEST-002"}

            for method, ranked in [
                ("Keyword", keyword),
                ("Semantic", semantic)
            ]:
                sources = [c for score, c in ranked]

                assert expected.issubset({
                    c["document_id"] for c in sources
                })

                assert not any(
                    c["revision"] == "R00"
                    for c in sources
                )

                conflicts = detect_conflicts(
                    sources, "New doors"
                )

                assert len(conflicts) == 1

                conflict = conflicts[0]

                assert conflict["recommended_outcome"] == (
                    "Ambiguous guidance"
                )

                assert {
                    x["source"]["document_id"]
                    for x in conflict["evidence"]
                } == expected

                assert {
                    x["value"] for x in conflict["evidence"]
                } == {"D", "N"}

                print(
                    "PASS:", method,
                    "retrieval and conflict detection"
                )

            a = next(
                c for c in clauses
                if c["document_id"] == "TEST-001"
            )
            b = next(
                c for c in clauses
                if c["document_id"] == "TEST-002"
            )

            same = dict(b, excerpt=a["excerpt"])
            obsolete = dict(b, status="Obsolete")
            related = dict(
                b,
                excerpt="Door tags must match the schedule."
            )

            negative_tests = [
                ("Matching requirements", [a, same],
                 "New doors"),
                ("Obsolete requirement", [a, obsolete],
                 "New doors"),
                ("Retained-door context", [a, b],
                 "Retained doors"),
                ("Unspecified context", [a, b],
                 "Unspecified"),
                ("Single requirement", [a], "New doors"),
                ("Related requirement", [a, related],
                 "New doors"),
                ("No evidence", [], "New doors")
            ]

            for name, sources, context in negative_tests:
                assert not detect_conflicts(
                    sources, context
                ), name
                print("PASS:", name)

        finally:
            search.ROOT = original_root

    _, final, warnings, pages = search.load()

    assert final == baseline
    assert len(pages) == 33
    assert not warnings

    print("PASS: Original corpus preserved")
    print("ALL EVIDENCE SAFEGUARD TESTS PASSED")


if __name__ == "__main__":
    run()
