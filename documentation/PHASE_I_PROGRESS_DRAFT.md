# BIM IQ — Development Phase I progress update
Surbhi Sethiya | 24–30 December 2026 | Draft pending live verification

The prototype uses Python, PyMuPDF, Pandas and Streamlit for keyword retrieval of synthetic architectural standards. The expanded corpus contains four PDFs (33 pages) and 25 synthetic review comments. No generative AI or compliance certification is claimed.

## Reproducible cases
1. Ask “What is our standard for tagging doors?” Expected evidence: DOC-001 R01 PDF page 3 clause 3.2, also repeated in DOR-001. The expanded corpus returns Review required because several clauses match; inspect the cited text rather than interpreting this as a contradiction.
2. Ask “How should retained existing doors be tagged during renovation?” Expected: No usable source. A reviewer must check the corpus before recording a suspected gap.

Both evidence checks ran against the packaged backend; see demo_test_log.txt. Live deployment of this update has not been verified. Add screenshots, live URL and actual reviewer observations before submission.

## Early next-phase prototype
Editable comment categories, conservative duplicate grouping, exact-page downloads and local SQLite draft decisions are included for early testing. These are not a claim of completion of the January milestones. Hosted persistence is not guaranteed.

## Next steps
Compare keyword and semantic retrieval, validate independent test sets, appoint a reviewer, measure workflow time and record errors. Proposed targets: recall@3 85%, classification accuracy 80%; not measured.
