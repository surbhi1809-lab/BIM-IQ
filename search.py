"""Conservative keyword baseline; not an LLM or compliance engine."""
from pathlib import Path
import csv,re
import fitz
ROOT=Path(__file__).resolve().parent
STOP=set('what is our the for how should be a an in on of to during are do does we must have and standard firm'.split())
def tokens(text):
 return {re.sub(r'(tagging|tagged|tags)$','tag',w.rstrip('s') if w not in ('tagging','tagged','tags') else w) for w in re.findall(r'[a-z]+',text.lower()) if w not in STOP}
def load(scope=None):
 with (ROOT/'data/source_register.csv').open(encoding='utf-8') as f: register=list(csv.DictReader(f))
 clauses=[]; warnings=[]; pages=[]
 for row in register:
  if row['status']!='Active' or (scope and row['scope']!=scope): continue
  with fitz.open(ROOT/'standards'/row['filename']) as doc:
   for i,page in enumerate(doc,1):
    text=page.get_text(); lines=text.splitlines()
    pages.append(dict(row,page=i,text=text,empty=not bool(text.strip())))
    if not text.strip(): warnings.append(f"{row['document_id']} page {i}: empty"); continue
    matches=list(re.finditer(r'^\d+\.\d+\s+.*$',text,re.M))
    for j,m in enumerate(matches):
     end=matches[j+1].start() if j+1<len(matches) else len(text)
     body=text[m.end():end].split('BIM IQ | Synthetic')[0].strip()
     clauses.append(dict(row,page=i,clause=m.group().strip(),excerpt=body))
 return register,clauses,warnings,pages
def search(question,clauses):
 q=tokens(question); ranked=[]
 for c in clauses:
  t=tokens(c['clause']+' '+c['excerpt']); overlap=q&t
  if overlap: ranked.append((len(overlap)/max(len(q),1),c))
 ranked.sort(key=lambda x:x[0],reverse=True)
 # Strict coverage: every substantive query term must occur in one clause.
 # This intentionally abstains on many paraphrases; no claim of semantic understanding.
 supported=[c for score,c in ranked if score==1]
 status='Supported' if len(supported)==1 else ('Multiple matching clauses' if supported else 'No usable source')
 return status,supported,ranked[:3]
if __name__=='__main__':
 _,clauses,warnings,_=load()
 with (ROOT/'data/demo_questions.csv').open() as f:
  for row in csv.DictReader(f):
   status,hits,near=search(row['question'],clauses); print(row['question'], '\n',status)
   for h in hits: print(h['document_id'],h['revision'],h['page'],h['clause'],h['excerpt'])
   # Expanded corpus can yield multiple matching passages; report actual status.
   if row['expected_status']=='No usable source': assert status=='No usable source'
   else: assert any(h['document_id']==row['document_id'] and str(h['page'])==row['page'] for h in hits)
   
 print('Two demo evidence checks passed. Not an independent evaluation.')
