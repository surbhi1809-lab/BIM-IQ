# BIM IQ — synthetic standards assistant
Python 3.10+ recommended. No API keys. Synthetic examples only, not for construction.

## Run locally
`python3 -m pip install -r requirements.txt`

`python3 search.py` runs two evidence checks.

`python3 -m streamlit run app.py` opens the application.

## Demo
Ask the two questions in documentation/PHASE_I_PROGRESS_DRAFT.md. In Draft decisions select New door tag consistency, inspect DOC-001 R01 page 3, record Existing rule with a reason and simulated reviewer. Select Retained door tagging, inspect near matches and confirm no renovation-specific clause, record Suspected gap with reason. Export drafts. Do not treat search failure as proof of a gap.

## Data and limits
Four PDFs, 25 synthetic comments. Source register records revision, status, scope and permission. Page index is built at runtime. Multiple matching clauses are conservatively flagged for review; this is not semantic conflict detection. Categories are editable in session. SQLite is local and may disappear on hosted restart. Do not upload private data or local databases. Candidate evaluation files are development material, not independent held-out tests. See documentation/REVIEW_CHECKLIST.md.
