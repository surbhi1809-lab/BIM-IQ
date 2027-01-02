"""Regression tests for BIM IQ comment grouping and traceability."""

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from workflow import group_comments, save_decision, decisions

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "data/review_comments.csv"


class CommentWorkflowTests(unittest.TestCase):

    def setUp(self):
        self.original_hash = hashlib.sha256(
            SOURCE.read_bytes()
        ).hexdigest()
        self.df = pd.read_csv(SOURCE)

    def tearDown(self):
        self.assertEqual(
            hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            self.original_hash
        )

    def fixture(self, **changes):
        repeat = self.df.iloc[[0]].copy()
        repeat["comment_id"] = "C026"
        for key, value in changes.items():
            repeat[key] = value
        return pd.concat(
            [self.df, repeat], ignore_index=True
        )

    def test_01_baseline(self):
        self.assertEqual(len(self.df), 25)
        self.assertEqual(len(group_comments(self.df)), 25)

    def test_02_exact_repeat(self):
        result = group_comments(self.fixture())
        self.assertEqual(len(result), 25)
        self.assertIn("C001, C026", result.original_ids.tolist())

    def test_03_different_asset(self):
        self.assertEqual(
            len(group_comments(self.fixture(asset_id="TEST-ASSET"))),
            26
        )

    def test_04_different_project(self):
        self.assertEqual(
            len(group_comments(self.fixture(project_id="TEST-PROJECT"))),
            26
        )

    def test_05_different_review(self):
        self.assertEqual(
            len(group_comments(self.fixture(review_id="TEST-REVIEW"))),
            26
        )

    def test_06_different_category(self):
        self.assertEqual(
            len(group_comments(self.fixture(category="Other"))),
            26
        )

    def test_07_different_wording(self):
        self.assertEqual(
            len(group_comments(self.fixture(
                comment_text="Door tag absent from plan."
            ))),
            26
        )

    def test_08_punctuation_difference(self):
        self.assertEqual(
            len(group_comments(self.fixture(
                comment_text="Door tag missing on plan!"
            ))),
            26
        )

    def test_09_missing_asset(self):
        self.assertEqual(
            len(group_comments(self.fixture(asset_id=""))),
            26
        )

    def test_10_missing_project(self):
        self.assertEqual(
            len(group_comments(self.fixture(project_id=""))),
            26
        )

    def test_11_missing_review(self):
        self.assertEqual(
            len(group_comments(self.fixture(review_id=""))),
            26
        )

    def test_12_duplicate_id_rejected(self):
        fixture = self.fixture()
        fixture.loc[25, "comment_id"] = "C001"
        with self.assertRaises(ValueError):
            group_comments(fixture)

    def test_13_blank_id_rejected(self):
        fixture = self.fixture()
        fixture.loc[25, "comment_id"] = ""
        with self.assertRaises(ValueError):
            group_comments(fixture)

    def test_14_edited_category_used(self):
        edited = self.df.copy()
        edited.loc[
            edited.comment_id == "C001", "category"
        ] = "Other"
        result = group_comments(edited)
        row = result.loc[result.original_ids == "C001"].iloc[0]
        self.assertEqual(row.category, "Other")
        self.assertEqual(
            self.df.iloc[0].category, "Door tagging"
        )

    def test_15_all_original_ids_retained(self):
        fixture = self.fixture()
        result = group_comments(fixture)
        recovered = [
            item.strip()
            for ids in result.original_ids
            for item in ids.split(",")
        ]
        self.assertEqual(
            sorted(recovered),
            sorted(fixture.comment_id.tolist())
        )

    def test_16_grouped_csv_roundtrip(self):
        result = group_comments(self.fixture())
        exported = pd.read_csv(
            io.StringIO(result.to_csv(index=False))
        )
        self.assertEqual(len(exported), 25)
        self.assertIn(
            "C001, C026", exported.original_ids.tolist()
        )

    def test_17_decision_traceability_roundtrip(self):
        result = group_comments(self.fixture())
        ids = result.loc[
            result.original_ids == "C001, C026",
            "original_ids"
        ].iloc[0]

        snapshot = {
            "schema_version": 1,
            "query": "Synthetic regression test question",
            "retrieval_method": "Keyword search",
            "retrieval_status": "No usable source",
            "architectural_context": "New doors",
            "corpus_hash": hashlib.sha256(
                b"synthetic regression fixture"
            ).hexdigest(),
            "searched_revisions": [],
            "ranked_candidates": []
        }

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.sqlite3"

            decision_id = save_decision(
                db,
                "Missing door identification",
                "Insufficient evidence",
                "Synthetic persistence test only.",
                "Simulated BIM coordinator",
                [],
                ids,
                simulated=True,
                snapshot=snapshot
            )

            saved = decisions(db)
            self.assertEqual(len(saved), 1)
            self.assertEqual(len(saved.columns), 19)

            row = saved.iloc[0]
            self.assertEqual(row.id, decision_id)
            self.assertEqual(row.original_ids, "C001, C026")
            self.assertEqual(row.status, "Draft")
            self.assertEqual(
                json.loads(row.retrieval_snapshot),
                snapshot
            )

            exported = pd.read_csv(
                io.StringIO(saved.to_csv(index=False))
            )
            self.assertEqual(
                exported.iloc[0].original_ids,
                "C001, C026"
            )
            self.assertEqual(
                json.loads(exported.iloc[0].retrieval_snapshot),
                snapshot
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
