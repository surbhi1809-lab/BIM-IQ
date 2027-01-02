from pathlib import Path
import sqlite3,json,re
import pandas as pd
from search import ROOT

def group_comments(df):
    """Collapse exact repeats only when asset identity is known."""
    df = df.fillna("").copy().reset_index(drop=True)

    required = [
        "comment_id", "project_id", "review_id",
        "asset_id", "comment_text", "category"
    ]

    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError("Missing comment fields: " + ", ".join(missing))

    for col in required:
        df[col] = df[col].astype(str)

    if df["comment_id"].str.strip().eq("").any():
        raise ValueError("Every comment requires an original ID")

    if df["comment_id"].duplicated().any():
        raise ValueError("Original comment IDs must be unique")

    df["normalized"] = (
        df.comment_text.str.lower()
        .str.replace(r"[^a-z0-9]+", " ", regex=True)
        .str.strip()
    )

    df["asset_key"] = df.apply(
        lambda r: r.asset_id if r.asset_id.strip()
        else r.comment_id,
        axis=1
    )

    known = (
        df["project_id"].str.strip().ne("")
        & df["review_id"].str.strip().ne("")
        & df["asset_id"].str.strip().ne("")
        & df["comment_text"].str.strip().ne("")
        & df["category"].str.strip().ne("")
    )

    df["_identity_guard"] = [
        "" if valid else f"unverified_row_{i}"
        for i, valid in enumerate(known)
    ]

    df["_exact_text"] = df["comment_text"]

    keys = [
        "project_id", "review_id", "asset_key",
        "normalized", "category",
        "_identity_guard", "_exact_text"
    ]

    unique = df.groupby(
        keys, dropna=False, sort=False
    ).agg(
        original_ids=("comment_id", lambda x: ", ".join(x)),
        comment_text=("comment_text", "first")
    ).reset_index()

    unique = unique.drop(
        columns=["_identity_guard", "_exact_text"]
    )

    unique["issue"] = unique.apply(
        lambda r: (
            "Retained door tagging"
            if r.category == "Door tagging"
            and re.search(r"retain|existing", r.normalized)
            else (
                "New door tag consistency"
                if r.category == "Door tagging"
                else r.category
            )
        ),
        axis=1
    )

    return unique


TRACEABILITY_COLUMNS = {
    "query": "TEXT",
    "retrieval_method": "TEXT",
    "retrieval_status": "TEXT",
    "architectural_context": "TEXT",
    "corpus_hash": "TEXT",
    "searched_revisions": "TEXT",
    "retrieval_snapshot": "TEXT",
    "other_guidance_checked": "TEXT",
    "traceability_version": "INTEGER"
}


def ensure_decision_schema(db):
    db.execute("BEGIN IMMEDIATE")

    db.execute(
        """CREATE TABLE IF NOT EXISTS decisions (
            id INTEGER PRIMARY KEY,
            created TEXT DEFAULT CURRENT_TIMESTAMP,
            issue TEXT,
            decision TEXT,
            reason TEXT,
            reviewer TEXT,
            simulated INTEGER,
            refs TEXT,
            original_ids TEXT,
            status TEXT
        )"""
    )

    existing = {
        row[1] for row in db.execute(
            "PRAGMA table_info(decisions)"
        )
    }

    for name, datatype in TRACEABILITY_COLUMNS.items():
        if name not in existing:
            db.execute(
                f"ALTER TABLE decisions "
                f"ADD COLUMN {name} {datatype}"
            )


def save_decision(
    path, issue, decision, reason, reviewer,
    refs, ids, simulated=True, snapshot=None,
    other_guidance_checked=None
):
    if not reason.strip() or not reviewer.strip():
        raise ValueError("Reason and reviewer required")

    metadata = [None] * 9

    if snapshot is not None:
        from decision_traceability import canonical_json

        required = [
            "schema_version", "query",
            "retrieval_method", "retrieval_status",
            "architectural_context", "corpus_hash",
            "searched_revisions", "ranked_candidates"
        ]

        if any(k not in snapshot for k in required):
            raise ValueError("Incomplete retrieval snapshot")

        if not snapshot["query"].strip():
            raise ValueError("Search question is required")

        if snapshot["schema_version"] != 1:
            raise ValueError("Unsupported snapshot version")

        if not re.fullmatch(
            r"[0-9a-f]{64}", snapshot["corpus_hash"]
        ):
            raise ValueError("Invalid corpus fingerprint")

        metadata = [
            snapshot["query"],
            snapshot["retrieval_method"],
            snapshot["retrieval_status"],
            snapshot["architectural_context"],
            snapshot["corpus_hash"],
            canonical_json(snapshot["searched_revisions"]),
            canonical_json(snapshot),
            other_guidance_checked,
            snapshot["schema_version"]
        ]

    with sqlite3.connect(path) as db:
        ensure_decision_schema(db)

        cursor = db.execute(
            """INSERT INTO decisions (
                issue, decision, reason, reviewer,
                simulated, refs, original_ids, status,
                query, retrieval_method, retrieval_status,
                architectural_context, corpus_hash,
                searched_revisions, retrieval_snapshot,
                other_guidance_checked, traceability_version
            ) VALUES (
                ?,?,?,?,?,?,?,?,
                ?,?,?,?,?,?,?,?,?
            )""",
            (
                issue, decision, reason, reviewer,
                int(simulated), json.dumps(refs),
                ids, "Draft", *metadata
            )
        )

        return cursor.lastrowid


def decisions(path):
    if not Path(path).exists():
        return pd.DataFrame()

    with sqlite3.connect(path) as db:
        ensure_decision_schema(db)

        return pd.read_sql_query(
            "SELECT * FROM decisions ORDER BY id DESC",
            db
        )
