import streamlit as st
import pandas as pd
from search import ROOT,load,search
st.set_page_config(page_title='BIM IQ | Phase II',layout='wide')

st.image(str(ROOT / "assets" / "bim_iq_logo.png"), width=480)
st.markdown("### AI-Powered Architectural Knowledge Assistant")

st.caption('Phase II | Synthetic corpus | Keyword and AI semantic retrieval')

register,clauses,warnings,pages=load()

m1, m2, m3 = st.columns(3)
m1.metric("Active standards", sum(r["status"] == "Active" for r in register))
m2.metric("Indexed pages", len(pages))
m3.metric("Knowledge clauses", len(clauses))
st.divider()

for warning in warnings: st.warning(warning)
a,b,c,d,e,f=st.tabs(['Ask BIM IQ','Source register','Review comments','Draft decisions','Retrieval comparison','Comment intelligence'])
with a:
 example=st.selectbox('Try a demonstration',['What is our standard for tagging doors?','How should retained existing doors be tagged during renovation?','Custom question'])
 q=st.text_input('Question',value='' if example=='Custom question' else example,key=example)
 if q.strip():
  status,hits,near=search(q,clauses)
  st.subheader(status)
  if status=='Supported': st.success('One clause meets the keyword coverage rule. Verify the source before applying it.')
  elif status=='Multiple matching clauses': st.info('Multiple clauses meet the keyword coverage rule. Read the cited passages together and verify their applicability; multiple matches do not imply a conflict.')
  else: st.warning('No clause meets the keyword coverage rule. Related passages may appear below. Search failure is not proof of a missing standard.')
  st.caption('Searched active documents: '+', '.join(r['document_id']+' '+r['revision'] for r in register if r['status']=='Active'))
  for h in hits or [x[1] for x in near]:
   st.markdown(f"**{h['title']} | {h['document_id']} | {h['revision']} | PDF page {h['page']}**")
   st.write(h['clause']); st.write(h['excerpt'])
   st.download_button('Open source PDF (download)',(ROOT/'standards'/h['filename']).read_bytes(),file_name=h['filename'],mime='application/pdf',key='src'+h['document_id']+str(h['page'])+h['clause'])
with b:
 st.dataframe(pd.DataFrame(register),hide_index=True)
 st.download_button('Download source register',(ROOT/'data/source_register.csv').read_bytes(),'source_register.csv')
with c:
 df=pd.read_csv(ROOT/'data/review_comments.csv'); df=st.data_editor(df,hide_index=True,disabled=[col for col in df.columns if col!='category'],key='comments')
 st.caption('Synthetic examples. Category edits apply to this session only.')
 st.download_button('Download comments',(ROOT/'data/review_comments.csv').read_bytes(),'review_comments.csv')

from workflow import group_comments,save_decision,decisions
import fitz
with b:
 st.caption(f"Indexed {len(pages)} pages; {sum(p['empty'] for p in pages)} empty pages.")
 st.download_button('Download page index',pd.DataFrame(pages).to_csv(index=False),'page_index.csv')
with d:
 st.warning('Draft demonstration only. Search failure is not proof of a missing standard. SQLite on Streamlit Cloud may reset; export decisions before leaving.')
 groups=group_comments(df)
 issue=st.selectbox('Issue cluster',sorted(groups.issue.unique()))
 rows=groups[groups.issue==issue]
 st.dataframe(rows[['project_id','review_id','asset_key','comment_text','original_ids']],hide_index=True)
 st.write(f"{len(rows)} distinct issue rows; {rows.project_id.nunique()} projects; {len(rows[['project_id','review_id']].drop_duplicates())} project/review pairs")
 question=st.text_input('Evidence query', 'How should retained existing doors be tagged during renovation?' if issue=='Retained door tagging' else 'What is our standard for tagging doors?' if issue=='New door tag consistency' else 'What is our standard for room tagging?',key='issue_'+issue)
 status,hits,near=search(question,clauses)
 st.write(status)
 refs=[]
 for i,h in enumerate(hits or [x[1] for x in near]):
  st.write(f"{h['document_id']} {h['revision']} | PDF page {h['page']} | {h['clause']}")
  st.write(h['excerpt'])
  refs.append({k:h[k] for k in ['document_id','revision','page','clause','excerpt']})
  with fitz.open(ROOT/'standards'/h['filename']) as source:
   with fitz.open() as single:
    single.insert_pdf(source,from_page=h['page']-1,to_page=h['page']-1)
    st.download_button('Download cited page',single.tobytes(),f"{h['document_id']}_page_{h['page']}.pdf",key=f'page_{i}')
 with st.form('decision'):
  reviewer=st.text_input('Reviewer name or simulated role', 'Simulated BIM coordinator')
  simulated=st.checkbox('Simulated reviewer',True)
  decision=st.selectbox('Draft decision',['Existing rule','Ambiguous guidance','Suspected gap','Insufficient evidence'])
  reason=st.text_area('Reason and evidence checked')
  if st.form_submit_button('Save draft'):
   try:
    save_decision(ROOT/'reviewer_local.sqlite3',issue,decision,reason,reviewer,refs,', '.join(rows.original_ids),simulated)
    st.success('Draft saved locally')
   except ValueError as e: st.error(str(e))
 saved=decisions(ROOT/'reviewer_local.sqlite3')
 st.dataframe(saved,hide_index=True)
 st.download_button('Export draft decisions',saved.to_csv(index=False),'draft_decisions.csv')


with e:
    st.header("Keyword vs Semantic Search")
    st.caption("Experimental retrieval comparison")

    query = st.text_input(
        "Enter an architectural standards question",
        "How should door identifiers correspond with the schedule?",
        key="comparison_query"
    )

    if st.button("Compare retrieval", key="compare"):
        if not query.strip():
            st.warning("Please enter a question.")
        else:
            left, right = st.columns(2)

            with left:
                st.subheader("Keyword search")
                status, hits, near = search(query, clauses)
                st.write(status)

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

    if st.button("Analyse review comments"):
        try:
            from comment_intelligence import classify_comments
            with st.spinner("Analysing architectural comments..."):
                st.session_state["ai_comments"] = classify_comments(df)
                st.session_state["ai_input"] = df.to_csv(index=False)
        except Exception as exc:
            st.session_state.pop("ai_comments", None)
            st.error(f"AI analysis unavailable: {exc}")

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

            st.subheader("Recurring architectural issues")
            st.bar_chart(summary["Issue_rows"])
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
                key="ai_comment_review"
            )

            st.download_button(
                "Export comment analysis",
                reviewed.to_csv(index=False),
                "bim_iq_comment_analysis.csv",
                mime="text/csv"
            )

            st.warning(
                "AI suggestions require human verification. "
                "Similarity scores are not accuracy percentages. "
                "Reviewer edits are session-based; export to retain them."
            )
