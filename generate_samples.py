from pathlib import Path
import csv
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
ROOT=Path(__file__).resolve().parent
sources=[('BIM-001','Architectural BIM Modelling Standards','R02',[[('1.1 Model organisation','Use approved project levels and maintain unique room numbers.'),('1.2 Room data','Record room name and number in each placed room.')],[('2.1 Door schedule','Record the door identifier, type and level in the door schedule.')]]),('DOC-001','Drawing and Annotation Standards','R01',[[('1.1 Drawing scope','Apply these fictional office rules to architectural documentation.')],[('2.1 Room tags','Show the room name and number on architectural plans.')],[('3.2 Door tagging','Every door shown on an architectural plan must have a unique door identification tag. The tag identifier must match the door schedule.')]]),('QC-001','Architectural Quality Control Checklist','R01',[[('1.1 Review procedure','Check sheet number, revision and drawing title before issue.'),('1.2 Review records','Record unresolved comments and assign a reviewer.')],[('2.1 Room review','Check room names and numbers against the room schedule.')]])]
styles=getSampleStyleSheet(); styles['Title'].textColor=HexColor('#164e63')
def footer(c,d):
 c.setFont('Helvetica',9); c.drawString(48,35,'BIM IQ | Synthetic training material - not a real firm standard'); c.drawRightString(545,35,f'Page {d.page}')
rows=[]
for id,title,rev,pages in sources:
 fn=f'{id}_{rev}.pdf'; story=[]
 for i,clauses in enumerate(pages):
  if i: story.append(PageBreak())
  story += [Paragraph('BIM IQ / SAMPLE STANDARDS',styles['Heading3']),Paragraph(title,styles['Title']),Paragraph(f'{id} | Revision {rev} | Active in demo corpus only',styles['Normal']),Spacer(1,20)]
  for heading,body in clauses: story += [Paragraph(heading,styles['Heading2']),Paragraph(body,styles['BodyText']),Spacer(1,12)]
 SimpleDocTemplate(str(ROOT/'standards'/fn),pagesize=A4,leftMargin=48,rightMargin=48,topMargin=48,bottomMargin=55).build(story,onFirstPage=footer,onLaterPages=footer)
 rows.append([id,title,rev,'Active','Architectural documentation',fn,len(pages),'AI-assisted synthetic example; editable and shareable for fellowship testing; no third-party firm data'])
def write(name,header,rows):
 with (ROOT/'data'/name).open('w',newline='',encoding='utf-8') as f: w=csv.writer(f);w.writerow(header);w.writerows(rows)
write('source_register.csv',['document_id','title','revision','status','scope','filename','pages','permission'],rows)
comments=[]
for i in range(25):
 if i<10: cat='Door tagging'; msg=['Door tag missing on plan.','Door identifier does not match schedule.','Duplicate door identification tag.'][i%3]
 elif i<18: cat='Door tagging'; msg=['Clarify tagging convention for retained existing doors.','Should retained doors have a separate tag prefix?'][i%2]
 else: cat='Room tagging'; msg=['Room number missing from tag.','Room name not shown on plan.'][i%2]
 comments.append([f'C{i+1:03}',f'P{1+i%5:02}',f'R{1+i%3:02}',f'A{i+1:03}',msg,cat,'Synthetic'])
write('review_comments.csv',['comment_id','project_id','review_id','asset_id','comment_text','category','provenance'],comments)
write('demo_questions.csv',['question','expected_status','document_id','revision','page','clause'],[['What is our standard for tagging doors?','Supported','DOC-001','R01',3,'3.2'],['How should retained existing doors be tagged during renovation?','No usable source','','','','']])
