"""Conservative keyword baseline; not an LLM or compliance engine."""
from pathlib import Path
import csv,re,hashlib
import fitz
ROOT=Path(__file__).resolve().parent
STOP=set('what is our the for how should be a an in on of to during are do does we must have and standard firm'.split())
def tokens(text):
 return {re.sub(r'(tagging|tagged|tags)$','tag',w.rstrip('s') if w not in ('tagging','tagged','tags') else w) for w in re.findall(r'[a-z]+',text.lower()) if w not in STOP}
VERIFIED_FRONT_MATTER = {
    ("DOR-001", "R01"): {
        "sha256": "86e52fb6b136517ad3982b3302c540bb2b8e1f8513b33ef5ba1a7f6800594df1",
        "pages": (1, 2)
    }
}

def load(scope=None):
    with (ROOT/'data/source_register.csv').open(encoding='utf-8') as f:
        register = list(csv.DictReader(f))

    clauses = []
    warnings = []
    pages = []

    for row in register:
        if row['status'] != 'Active':
            continue
        if scope and row['scope'] != scope:
            continue

        label = row['document_id'] + " " + row['revision']
        path = ROOT/'standards'/row['filename']

        if not path.is_file():
            warnings.append(f"{label}: Missing PDF; document skipped.")
            continue

        doc_pages = []
        doc_clauses = []

        try:
            verified = VERIFIED_FRONT_MATTER.get(
                (row["document_id"], row["revision"]), {}
            )
            verified_pages = (
                verified.get("pages", ())
                if verified.get("sha256") ==
                hashlib.sha256(path.read_bytes()).hexdigest()
                else ()
            )

            with fitz.open(path) as doc:
                if doc.needs_pass:
                    raise ValueError("Password-protected PDF")

                if len(doc) == 0:
                    raise ValueError("PDF contains no pages")

                expected = row.get('pages', '')
                if expected.isdigit() and int(expected) != len(doc):
                    warnings.append(
                        f"{label}: Registered and actual page counts differ."
                    )

                for i, page in enumerate(doc, 1):
                    text = page.get_text()
                    matches = list(re.finditer(
                        r'^\d+\.\d+\s+.*$', text, re.M
                    ))

                    if not text.strip():
                        coverage = "Empty page"
                        warnings.append(f"{label} page {i}: Empty page.")

                    elif not matches and i in verified_pages:
                        coverage = "Verified front matter"

                    elif not matches:
                        coverage = "Text without numbered clauses"
                        warnings.append(
                            f"{label} page {i}: Text extracted but no "
                            "searchable numbered clauses. Review coverage."
                        )

                    else:
                        coverage = "Searchable clauses"

                    doc_pages.append(dict(
                        row,
                        page=i,
                        text=text,
                        empty=not bool(text.strip()),
                        clause_count=len(matches),
                        coverage=coverage
                    ))

                    for j, m in enumerate(matches):
                        end = (
                            matches[j+1].start()
                            if j+1 < len(matches)
                            else len(text)
                        )
                        body = text[m.end():end].split(
                            'BIM IQ | Synthetic'
                        )[0].strip()

                        doc_clauses.append(dict(
                            row,
                            page=i,
                            clause=m.group().strip(),
                            excerpt=body
                        ))

        except Exception as exc:
            warnings.append(
                f"{label}: Unreadable or extraction failed; "
                f"document skipped ({type(exc).__name__})."
            )
            continue

        pages.extend(doc_pages)
        clauses.extend(doc_clauses)

    return register, clauses, warnings, pages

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
