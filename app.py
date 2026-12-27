import streamlit as st
import pandas as pd
from search import ROOT,load,search
st.set_page_config(page_title='BIM IQ | Phase I',layout='wide')
st.title('BIM IQ · Standards assistant')
st.caption('Phase I | Synthetic demonstration corpus | Keyword search, not generative AI')
register,clauses,warnings,pages=load()
for warning in warnings: st.warning(warning)
a,b,c,d=st.tabs(['Ask BIM IQ','Source register','Review comments','Draft decisions'])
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
  # Manage saved drafts
 st.divider()
 st.subheader("Manage saved drafts")

 if not saved.empty:
    drafts = saved[saved["status"] == "Draft"]

    if not drafts.empty:
        selected_id = st.selectbox(
            "Select draft to delete",
            drafts["id"].tolist(),
            format_func=lambda x: (
                f"ID {x} | "
                f"{drafts.loc[drafts['id'] == x, 'issue'].iloc[0]} | "
                f"{drafts.loc[drafts['id'] == x, 'decision'].iloc[0]}"
            )
        )

        confirmed = st.checkbox(
            "I confirm deletion of this draft",
            key=f"confirm_delete_{selected_id}"
        )

        if st.button("Delete selected draft", disabled=not confirmed):
            import sqlite3

            with sqlite3.connect(ROOT / "reviewer_local.sqlite3") as db:
                db.execute(
                    "DELETE FROM decisions WHERE id = ? AND status = ?",
                    (int(selected_id), "Draft")
                )

            st.rerun()
    else:
        st.info("No drafts available for deletion.")
 else:
    st.info("No saved decisions yet.")
 st.download_button('Export draft decisions',saved.to_csv(index=False),'draft_decisions.csv')
