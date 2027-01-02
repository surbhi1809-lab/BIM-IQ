import streamlit as st
from applicability import assess_applicability
from conflict_detection import detect_conflicts
from decision_traceability import build_snapshot, canonical_json
from evidence_validation import (
    EVIDENCE_ROLES,
    DECISION_OUTCOMES,
    validate_evidence_decision
)
import hashlib
import json
import pandas as pd
from search import ROOT,load,search
st.set_page_config(page_title='BIM IQ | Phase II',layout='wide')

st.image(str(ROOT / "assets" / "bim_iq_logo.png"), width=480)
st.markdown("### AI-Powered Architectural Knowledge Assistant")

st.caption('Phase II | Synthetic corpus | Keyword and AI semantic retrieval')

register,clauses,warnings,pages=load()

searched_revisions = sorted({
    c["document_id"] + " " + c["revision"]
    for c in clauses
})

searched_label = ", ".join(searched_revisions) or "None"

coverage_rows = []

for r in register:
    if r["status"] != "Active":
        continue

    dp = [
        p for p in pages
        if p["document_id"] == r["document_id"]
        and p["revision"] == r["revision"]
    ]

    searchable = sum(p["clause_count"] > 0 for p in dp)

    coverage_rows.append({
        "Document": r["document_id"],
        "Revision": r["revision"],
        "Registered pages": int(r["pages"]),
        "Processed pages": len(dp),
        "Text-extracted pages": sum(not p["empty"] for p in dp),
        "Searchable pages": searchable,
        "Front matter": sum(
            p["coverage"] == "Verified front matter" for p in dp
        ),
        "Empty pages": sum(p["empty"] for p in dp),
        "Unexpected unindexed": sum(
            p["coverage"] == "Text without numbered clauses"
            for p in dp
        ),
        "Clauses": sum(p["clause_count"] for p in dp),
        "Retrieval availability": (
            "Searchable" if searchable
            else "No searchable content" if dp
            else "Skipped or unavailable"
        )
    })

coverage_df = pd.DataFrame(coverage_rows)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Active standards", sum(r["status"] == "Active" for r in register))
m2.metric("Searchable standards", len(searched_revisions))
m3.metric("Text-extracted pages", sum(not p["empty"] for p in pages))
m4.metric("Knowledge clauses", len(clauses))
st.divider()

if warnings:
    st.warning(
        "Knowledge coverage is incomplete or requires review. "
        "Search results may omit relevant requirements."
    )
    for warning in warnings:
        st.warning(warning)
a,b,c,d,e,f,g=st.tabs(['Ask BIM IQ','Source register','Review comments','Draft decisions','Retrieval comparison','Comment intelligence','Evidence intelligence'])
with a:
 example=st.selectbox('Try a demonstration',['What is our standard for tagging doors?','How should retained existing doors be tagged during renovation?','Custom question'])
 q=st.text_input('Question',value='' if example=='Custom question' else example,key=example)
 if q.strip():
  status,hits,near=search(q,clauses)
  st.subheader(status)
  if status=='Supported': st.success('One clause meets the keyword coverage rule. Verify the source before applying it.')
  elif status=='Multiple matching clauses': st.info('Multiple clauses meet the keyword coverage rule. Read the cited passages together and verify their applicability; multiple matches do not imply a conflict.')
  else: st.warning('No clause meets the keyword coverage rule. Related passages may appear below. Search failure is not proof of a missing standard.')
  st.caption("Searched active revisions: " + searched_label)
  for h in hits or [x[1] for x in near]:
   st.markdown(f"**{h['title']} | {h['document_id']} | {h['revision']} | PDF page {h['page']}**")
   st.write(h['clause']); st.write(h['excerpt'])
   st.download_button('Open source PDF (download)',(ROOT/'standards'/h['filename']).read_bytes(),file_name=h['filename'],mime='application/pdf',key='src'+h['document_id']+str(h['page'])+h['clause'])
with b:
 st.dataframe(pd.DataFrame(register),hide_index=True)
 st.download_button('Download source register',(ROOT/'data/source_register.csv').read_bytes(),'source_register.csv')
with c:
    st.header("Architectural Review Comments")

    original_comments = pd.read_csv(
        ROOT / "data/review_comments.csv"
    )

    st.caption(
        "Synthetic architectural review records. "
        "Only the category can be edited."
    )

    df = st.data_editor(
        original_comments,
        hide_index=True,
        disabled=[
            col for col in original_comments.columns
            if col != "category"
        ],
        column_config={
            "category": st.column_config.SelectboxColumn(
                "Category",
                options=[
                    "Door tagging",
                    "Room tagging",
                    "Other"
                ],
                required=True
            )
        },
        key="comments"
    )

    changed_categories = int(
        (
            df["category"].fillna("")
            != original_comments["category"].fillna("")
        ).sum()
    )

    m1, m2, m3 = st.columns(3)

    m1.metric("Original comments", len(original_comments))
    m2.metric("Edited categories", changed_categories)
    m3.metric("Current comments", len(df))

    if changed_categories:
        st.info(
            "Category corrections will be used in the "
            "next comment analysis. Export edited comments "
            "to retain your corrections."
        )

    st.subheader("Comment exports")

    left, right = st.columns(2)

    left.download_button(
        "Download original comments",
        (ROOT / "data/review_comments.csv").read_bytes(),
        file_name="bim_iq_original_comments.csv",
        mime="text/csv",
        key="download_original_comments"
    )

    right.download_button(
        "Download edited comments",
        df.to_csv(index=False),
        file_name="bim_iq_edited_comments.csv",
        mime="text/csv",
        key="download_edited_comments"
    )

    st.caption(
        "The original CSV remains unchanged. "
        "Category corrections are session-based "
        "and are not automatically saved to disk."
    )


from workflow import group_comments,save_decision,decisions
import fitz
with b:
 st.subheader("Architectural Knowledge Coverage")
 st.dataframe(coverage_df, hide_index=True)

 c1, c2, c3, c4 = st.columns(4)
 c1.metric("Searchable pages", sum(p["clause_count"] > 0 for p in pages))
 c2.metric("Verified front matter", sum(
     p["coverage"] == "Verified front matter" for p in pages
 ))
 c3.metric("Empty pages", sum(p["empty"] for p in pages))
 c4.metric("Unexpected unindexed", sum(
     p["coverage"] == "Text without numbered clauses" for p in pages
 ))

 st.caption("Searched active revisions: " + searched_label)

 st.info(
     "Verified front matter is excluded from numbered-clause retrieval. "
     "Document control and scope remain important for applicability."
 )

 if not warnings:
     st.success("No unexpected extraction warnings in the current corpus.")

 st.caption(
     "Coverage counts describe extraction, not architectural "
     "correctness or completeness of firm knowledge."
 )

 st.download_button(
     "Download document coverage report",
     coverage_df.to_csv(index=False),
     "bim_iq_document_coverage.csv",
     mime="text/csv"
 )
 st.download_button('Download page index',pd.DataFrame(pages).to_csv(index=False),'page_index.csv')
with d:
    st.header("Architectural Decision History")
    st.info(
        "Create new decisions through Evidence intelligence. "
        "Historical decisions are read-only."
    )

    saved = decisions(ROOT / "reviewer_local.sqlite3")

    if saved.empty:
        st.info("No saved decisions yet.")
    else:
        history = saved.copy()
        history["Traceability"] = history[
            "traceability_version"
        ].apply(
            lambda v: "Legacy - incomplete traceability"
            if pd.isna(v) else "Recorded snapshot"
        )

        st.dataframe(
            history[[
                "id", "created", "issue", "decision",
                "reviewer", "status", "Traceability"
            ]],
            hide_index=True
        )

        chosen_id = st.selectbox(
            "Reopen saved decision",
            saved["id"].tolist(),
            key="reopen_decision_id"
        )

        record = saved.loc[
            saved["id"] == chosen_id
        ].iloc[0]

        st.subheader(record["decision"])
        st.write("Issue:", record["issue"])
        st.write("Reviewer:", record["reviewer"])
        st.write("Simulated reviewer:", bool(record["simulated"]))
        st.write("Original comment IDs:", record["original_ids"])
        st.write("Reason:", record["reason"])

        if pd.isna(record["traceability_version"]):
            st.warning(
                "Legacy record. Original query, retrieval "
                "status and corpus fingerprint were not captured."
            )
        else:
            snapshot = json.loads(
                record["retrieval_snapshot"]
            )
            st.write("Original question:", snapshot["query"])
            st.write("Method:", snapshot["retrieval_method"])
            st.write("Status:", snapshot["retrieval_status"])
            st.write("Context:", snapshot["architectural_context"])
            st.write(
                "Additional guidance checked:",
                record["other_guidance_checked"] or "Not recorded"
            )
            with st.expander("Original retrieval snapshot"):
                st.json(snapshot)

        st.subheader("Saved evidence")
        st.json(json.loads(record["refs"]))

        st.download_button(
            "Export draft decisions",
            saved.to_csv(index=False),
            "draft_decisions.csv",
            mime="text/csv"
        )

    st.caption(
        "Drafts are not approved firm standards. "
        "Export decisions before leaving a hosted session."
    )


with e:
    st.header("Keyword vs Semantic Search")
    st.caption("Experimental retrieval comparison")
    st.caption("Searched active revisions: " + searched_label)

    query = st.text_input(
        "Enter an architectural standards question",
        "How should door identifiers correspond with the schedule?",
        key="comparison_query"
    )

    if st.button("Compare retrieval", key="compare"):
        st.session_state["last_comparison_query"] = query

    if st.session_state.get("last_comparison_query") == query:
        if not query.strip():
            st.warning("Please enter a question.")
        else:
            left, right = st.columns(2)

            with left:
                st.subheader("Keyword search")
                status, hits, near = search(query, clauses)
                st.write(status)
                st.caption("Keyword coverage result, not a determination of whether a standard exists.")

                for score, h in near:
                    st.markdown(
                        f"**{h['document_id']} | "
                        f"{h['revision']} | Page {h['page']}**"
                    )
                    st.caption(f"Word coverage: {score:.3f}")
                    st.write(h["clause"])
                    st.write(h["excerpt"])
                    st.divider()

            with right:
                st.subheader("AI semantic search")

                try:
                    from semantic_search import semantic_search

                    with st.spinner("Retrieving evidence..."):
                        results = semantic_search(query, clauses)

                    st.info("Candidate evidence - reviewer verification required.")

                    for i, (score, h) in enumerate(results):
                        st.markdown(
                            f"**{h['document_id']} | "
                            f"{h['revision']} | Page {h['page']}**"
                        )
                        st.caption(f"Cosine similarity: {score:.3f}")
                        st.write(h["clause"])
                        st.write(h["excerpt"])

                        st.download_button(
                            "Download source PDF",
                            (ROOT / "standards" / h["filename"]).read_bytes(),
                            file_name=h["filename"],
                            key=f"semantic_source_{i}"
                        )
                        st.divider()

                except Exception as exc:
                    st.error(f"Semantic search unavailable: {exc}")

            st.warning(
                "Similarity is not answer correctness. "
                "Search failure is not proof of a missing standard."
            )


with f:
    st.header("AI Comment Intelligence")
    st.caption(
        "Identify recurring architectural review issues "
        "using semantic classification."
    )

    current_input = df.to_csv(index=False)

    if (
        "ai_comments" in st.session_state
        and st.session_state.get("ai_input") != current_input
    ):
        st.session_state.pop("ai_comments", None)
        st.session_state.pop("ai_input", None)
        st.session_state["analysis_invalidated"] = True

    st.caption(
        "Running a new analysis resets previous reviewer "
        "classification corrections. Export them first."
    )

    if st.button("Analyse review comments"):
        try:
            from comment_intelligence import classify_comments
            with st.spinner("Analysing architectural comments..."):
                st.session_state["ai_comments"] = classify_comments(df)
                st.session_state["ai_input"] = current_input
                st.session_state["analysis_generation"] = (
                    st.session_state.get("analysis_generation", 0) + 1
                )
                st.session_state["analysis_invalidated"] = False
        except Exception as exc:
            st.session_state.pop("ai_comments", None)
            st.session_state.pop("ai_input", None)
            st.session_state["analysis_invalidated"] = True
            st.error(f"AI analysis unavailable: {exc}")

    if st.session_state.get("analysis_invalidated", False):
        st.warning(
            "Comments have changed. Previous classifications "
            "and reviewer corrections are no longer current. "
            "Run the analysis again."
        )

    if "ai_comments" in st.session_state:
        if st.session_state["ai_input"] != df.to_csv(index=False):
            st.warning("Comments have changed. Run the analysis again.")
        else:
            result = st.session_state["ai_comments"]

            x, y, z = st.columns(3)
            x.metric("Original comments", len(df))
            y.metric("Distinct issue rows", len(result))
            z.metric(
                "Suggested issue groups",
                result.loc[
                    result.suggested_issue != "Unclassified",
                    "suggested_issue"
                ].nunique()
            )

            summary = result.groupby("suggested_issue").agg(
                Issue_rows=("original_ids", "size"),
                Projects=("project_id", "nunique")
            )

            st.subheader("AI-suggested recurring architectural issues")
            st.caption(
                "This summary shows AI suggestions before "
                "reviewer corrections."
            )
            st.bar_chart(summary.reset_index(), x="suggested_issue", y="Issue_rows", horizontal=True)
            st.dataframe(summary)

            st.subheader("Review AI-suggested classifications")

            edited = result[[
                "original_ids",
                "project_id",
                "review_id",
                "asset_key",
                "comment_text",
                "category",
                "suggested_issue",
                "similarity",
                "score_margin",
                "review_status"
            ]].copy()

            edited["reviewer_issue"] = edited["suggested_issue"]
            edited["reviewed"] = False

            reviewed = st.data_editor(
                edited,
                hide_index=True,
                disabled=[
                    col for col in edited.columns
                    if col not in ["reviewer_issue", "reviewed"]
                ],
                key=(
                    "ai_comment_review_"
                    + str(st.session_state.get("analysis_generation", 0))
                )
            )

            effective = reviewed.copy()

            effective["effective_issue"] = effective["suggested_issue"]

            confirmed = effective["reviewed"].fillna(False).astype(bool)

            effective.loc[confirmed, "effective_issue"] = (
                effective.loc[confirmed, "reviewer_issue"]
                .fillna("Unclassified")
                .replace("", "Unclassified")
            )

            st.subheader("Current classification summary")

            reviewed_summary = effective.groupby(
                "effective_issue"
            ).agg(
                Issue_rows=("original_ids", "size"),
                Reviewed_rows=("reviewed", "sum"),
                Projects=("project_id", "nunique")
            )

            st.dataframe(reviewed_summary)

            st.caption(
                "Confirmed reviewer corrections are used here. "
                "Unreviewed records remain AI suggestions."
            )

            st.download_button(
                "Export comment analysis",
                effective.to_csv(index=False),
                "bim_iq_comment_analysis.csv",
                mime="text/csv"
            )

            st.warning(
                "AI suggestions require human verification. "
                "Similarity scores are not accuracy percentages. "
                "Reviewer edits are session-based; export to retain them."
            )


with g:
    st.header("Architectural Evidence Intelligence")
    st.caption(
        "Connect recurring review issues with traceable "
        "architectural standards."
    )

    questions = {
        "Missing door identification":
            "What are the requirements for door identification tags?",
        "Door schedule mismatch":
            "How should door identifiers correspond with the door schedule?",
        "Duplicate door identification":
            "Must door identification tags be unique?",
        "Retained door tagging convention":
            "How should retained existing doors be tagged during renovation?",
        "Missing room number":
            "What are the requirements for room numbering and tags?",
        "Missing room name":
            "What are the requirements for displaying room names?"
    }

    if (
        "ai_comments" not in st.session_state
        or st.session_state.get("ai_input") != df.to_csv(index=False)
    ):
        st.info(
            "Run Analyse review comments in the "
            "Comment intelligence tab first."
        )
    else:
        verified = effective.copy()

        available = sorted(
            verified["effective_issue"].unique()
        )

        selected = st.selectbox(
            "Select architectural issue",
            available,
            key=(
                "evidence_issue_"
                + str(st.session_state.get("analysis_generation", 0))
            )
        )

        selected_rows = verified[
            verified["effective_issue"] == selected
        ]

        k1, k2, k3, k4 = st.columns(4)

        k1.metric("Issue records", len(selected_rows))
        k2.metric(
            "Projects",
            selected_rows.project_id.nunique()
        )
        k3.metric(
            "Project/review pairs",
            len(selected_rows[
                ["project_id", "review_id"]
            ].drop_duplicates())
        )
        k4.metric(
            "Reviewed records",
            int(selected_rows.reviewed.sum())
        )

        st.subheader("Related review comments")

        st.dataframe(
            selected_rows[[
                "original_ids",
                "project_id",
                "review_id",
                "comment_text",
                "reviewed"
            ]],
            hide_index=True
        )

        st.info(
            "Unreviewed classifications remain AI suggestions."
        )

        generation = str(
            st.session_state.get("analysis_generation", 0)
        )

        evidence_query = st.text_input(
            "Standards evidence question",
            questions.get(selected, selected),
            key="evidence_question_" + generation + "_" + selected
        )

        context = st.selectbox(
            "Architectural context",
            ["Unspecified", "New doors", "Retained doors"],
            key="architectural_context_" + generation + "_" + selected
        )

        st.caption(
            "Select the actual project condition. "
            "Relevant evidence is not necessarily applicable."
        )

        method = st.radio(
            "Retrieval method",
            ["AI semantic search", "Keyword search"],
            horizontal=True,
            key="evidence_method_" + generation
        )


        if evidence_query.strip():
            candidates = []
            actual_method = method

            if method == "AI semantic search":
                try:
                    from semantic_search import semantic_search
                    candidates = semantic_search(
                        evidence_query, clauses
                    )
                    status = (
                        "Candidate evidence only"
                        if candidates else "No candidate evidence"
                    )
                except Exception as exc:
                    st.warning(
                        f"AI unavailable: {exc}. "
                        "Using keyword fallback."
                    )
                    actual_method = "Keyword search"
                    status, hits, candidates = search(
                        evidence_query, clauses
                    )
            else:
                status, hits, candidates = search(
                    evidence_query, clauses
                )

            st.write(status)
            st.caption("Actual retrieval method: " + actual_method)

            snapshot = build_snapshot(
                evidence_query, actual_method, status,
                context, register, clauses, pages,
                warnings, candidates
            )

            state_payload = {
                "analysis_generation": generation,
                "issue": selected,
                "query": evidence_query,
                "method": actual_method,
                "status": status,
                "context": context,
                "corpus": snapshot["corpus_hash"],
                "candidates": snapshot["ranked_candidates"],
                "comments": selected_rows.to_json(
                    orient="records"
                )
            }

            state_key = hashlib.sha256(
                canonical_json(state_payload).encode("utf-8")
            ).hexdigest()

            st.subheader("Candidate standards evidence")

            st.caption("Searched active revisions: " + searched_label)

            conflicts = detect_conflicts(
                [h for score, h in candidates],
                context
            )

            def evidence_identity(source):
                return (
                    source["document_id"],
                    source["revision"],
                    source["page"],
                    source["clause"],
                    source["excerpt"]
                )

            conflict_keys = {
                evidence_identity(item["source"])
                for conflict in conflicts
                for item in conflict["evidence"]
            }

            if conflicts:
                st.warning(
                    "Potential conflict detected. "
                    "Recommended outcome: Ambiguous guidance. "
                    "Do not select a requirement solely because "
                    "it has a higher retrieval score."
                )

                for conflict in conflicts:
                    st.write(conflict["reason"])

                    for item in conflict["evidence"]:
                        source = item["source"]

                        st.markdown(
                            "**"
                            + source["document_id"]
                            + " | "
                            + source["revision"]
                            + " | PDF page "
                            + str(source["page"])
                            + " | "
                            + source["clause"]
                            + "**"
                        )

                        st.write(source["excerpt"])

                st.caption(
                    "Check both conflicting passages below "
                    "before recording ambiguous guidance."
                )

            else:
                st.caption(
                    "No explicit new-door prefix conflict "
                    "detected among retrieved candidates. "
                    "This is not proof of consistent guidance."
                )

            refs = []
            applicable_refs = []

            for i, (score, h) in enumerate(candidates):
                assessment = assess_applicability(h, context)
                blocked = assessment["applicability"] in (
                    "Excluded", "Out of scope"
                )
                with st.expander(
                    f"{h['document_id']} | "
                    f"{h['revision']} | "
                    f"PDF page {h['page']} | "
                    f"{h['clause']}",
                    expanded=True
                ):
                    st.write(h["title"])
                    st.caption(
                        f"Retrieval score: {score:.3f}"
                    )
                    st.write(h["excerpt"])

                    st.caption(
                        "Source scope: " + assessment["scope"]
                        + " | Revision status: " + assessment["status"]
                    )

                    message = (
                        assessment["applicability"] + ": "
                        + assessment["reason"]
                    )

                    if blocked:
                        st.warning(message)
                    else:
                        st.info(message)

                    source_path = (
                        ROOT / "standards" / h["filename"]
                    )

                    col1, col2 = st.columns(2)

                    with fitz.open(source_path) as source:
                        with fitz.open() as single:
                            single.insert_pdf(
                                source,
                                from_page=h["page"] - 1,
                                to_page=h["page"] - 1
                            )
                            col1.download_button(
                                "Download cited page",
                                single.tobytes(),
                                f"{h['document_id']}_page_{h['page']}.pdf",
                                mime="application/pdf",
                                key=f"ev_page_{i}"
                            )

                    col2.download_button(
                        "Download full standard",
                        source_path.read_bytes(),
                        h["filename"],
                        mime="application/pdf",
                        key=f"ev_full_{i}"
                    )


                    checked = st.checkbox(
                        "I have checked this evidence",
                        key=f"checked_{state_key}_{i}"
                    )

                    if checked:
                        roles = (
                            ["Related but not applicable"]
                            if blocked else list(EVIDENCE_ROLES)
                        )

                        role = st.selectbox(
                            "Reviewer-assigned evidence role",
                            roles,
                            index=None,
                            placeholder="Select evidence role",
                            key=f"role_{state_key}_{i}"
                        )

                        ref = {
                            k: h[k] for k in [
                                "document_id",
                                "revision",
                                "page",
                                "clause",
                                "excerpt"
                            ]
                        }

                        ref.update(assessment)
                        ref["rank"] = i + 1
                        ref["score"] = float(score)
                        ref["evidence_role"] = role
                        ref["potential_conflict"] = (
                            evidence_identity(h) in conflict_keys
                        )

                        refs.append(ref)

            if not candidates:
                st.warning("No candidate passages retrieved.")

            st.warning(
                "Similarity is not correctness. "
                "Search failure is not proof of a missing "
                "standard. Human verification is required."
            )

            st.subheader("Architectural reviewer decision")


            with st.form("decision_" + state_key):
                reviewer = st.text_input(
                    "Reviewer name or role",
                    "Simulated BIM coordinator"
                )

                simulated = st.checkbox(
                    "Simulated reviewer", True
                )

                outcome = st.selectbox(
                    "Proposed decision",
                    list(DECISION_OUTCOMES),
                    index=None,
                    placeholder="Select reviewer decision"
                )

                rationale = st.text_area(
                    "Reason and evidence checked"
                )

                guidance = st.text_area(
                    "Additional project or firm guidance checked",
                    help="Required before proposing a suspected gap."
                )

                submitted = st.form_submit_button(
                    "Save evidence decision as draft"
                )

                if submitted:
                    try:
                        validate_evidence_decision(
                            outcome, refs, conflicts, guidance
                        )

                        decision_id = save_decision(
                            ROOT / "reviewer_local.sqlite3",
                            selected,
                            outcome,
                            rationale,
                            reviewer,
                            refs,
                            ", ".join(
                                selected_rows.original_ids
                            ),
                            simulated,
                            snapshot=snapshot,
                            other_guidance_checked=guidance
                        )

                        st.success(
                            f"Evidence decision {decision_id} "
                            "saved as a traceable draft."
                        )

                    except ValueError as exc:
                        st.error(str(exc))

            st.subheader("Saved draft decisions")

            saved_evidence = decisions(
                ROOT / "reviewer_local.sqlite3"
            )

            st.dataframe(
                saved_evidence,
                hide_index=True
            )

            st.download_button(
                "Export evidence decisions",
                saved_evidence.to_csv(index=False),
                "bim_iq_evidence_decisions.csv",
                mime="text/csv",
                key="export_evidence_decisions"
            )

            st.caption(
                "Drafts are not approved firm standards. "
                "Local storage may reset on cloud deployment."
            )
