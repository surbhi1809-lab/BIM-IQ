import streamlit as st
import pandas as pd
from search import ROOT,load,search
st.set_page_config(page_title='BIM IQ | Phase I',layout='wide')
st.title('BIM IQ · Standards assistant')
st.caption('Phase I | Synthetic demonstration corpus | Keyword search, not generative AI')
register,clauses,warnings=load()
for warning in warnings: st.warning(warning)
a,b,c=st.tabs(['Ask BIM IQ','Source register','Review comments'])
with a:
 example=st.selectbox('Try a demonstration',['What is our standard for tagging doors?','How should retained existing doors be tagged during renovation?','Custom question'])
 q=st.text_input('Question',value='' if example=='Custom question' else example,key=example)
 if q.strip():
  status,hits,near=search(q,clauses)
  st.subheader(status)
  if status=='Supported': st.success('One clause meets the keyword coverage rule. Verify the source before applying it.')
  else: st.warning('No unique verified answer. Do not infer a missing standard from search failure alone; reviewer verification is required.')
  st.caption('Searched active documents: '+', '.join(r['document_id']+' '+r['revision'] for r in register if r['status']=='Active'))
  for h in hits or [x[1] for x in near]:
   st.markdown(f"**{h['title']} | {h['document_id']} | {h['revision']} | PDF page {h['page']}**")
   st.write(h['clause']); st.write(h['excerpt'])
   st.download_button('Open source PDF (download)',(ROOT/'standards'/h['filename']).read_bytes(),file_name=h['filename'],mime='application/pdf',key='src'+h['document_id']+str(h['page'])+h['clause'])
with b:
 st.dataframe(pd.DataFrame(register),hide_index=True)
 st.download_button('Download source register',(ROOT/'data/source_register.csv').read_bytes(),'source_register.csv')
with c:
 df=pd.read_csv(ROOT/'data/review_comments.csv'); st.dataframe(df,hide_index=True)
 st.caption('Synthetic, manually labelled examples. Automated grouping and reviewer decisions are deferred.')
 st.download_button('Download comments',(ROOT/'data/review_comments.csv').read_bytes(),'review_comments.csv')
