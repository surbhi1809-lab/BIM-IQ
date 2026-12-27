# Technical review response — 27 December 2026
Basis: Superbuilt AI technical proposal evaluation, 22 December, pp. 1–7.

| Requirement | Evidence / status |
|---|---|
| Workflow frequency and cost (p2) | Unmeasured; validation/workflow_observations.csv; compare tag/filter issue log |
| Page extraction, register, empty pages (p3) | search.py; source register and downloadable page index |
| Editable categories and duplicate IDs (p3) | workflow.py and app.py; exact same asset/project/review/text only; edits session-only |
| Keyword evidence (p3) | Multiple full matches require review, not automatic conflict resolution; near matches shown |
| Draft decisions (p3) | SQLite with reviewer, reason, source passages and original IDs; simulated by default |
| Evaluation (p4) | Candidate tests and rubric in validation; not independently validated or frozen; group paraphrases and duplicates before splitting |
| Risk controls (p5) | Synthetic only; active status filter; optional scope filter in backend, not yet exposed in UI; no paid models; draft only |
| Milestones (p6–7) | Phase I: source register, corpus, CSV, two reproducible searches. Phase II: grouping and semantic comparison. Jan 10–16: complete decision workflow. |

## Outstanding
Professional reviewer appointment, real workflow timing, scope selector and conflicting-revision test fixtures, semantic retrieval comparison, independent held-out evaluation, durable hosted storage, draft guideline text workflow, full UI testing. No accuracy or time savings claimed. No Revit/ACC integration or drawing analysis required now. Candidate evaluation files in this public package are development material, not a secret held-out test set. Create independent held-out cases outside the public repository.
