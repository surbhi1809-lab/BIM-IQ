from pathlib import Path
import sqlite3,json,re
import pandas as pd
from search import ROOT

def group_comments(df):
    df=df.fillna('').copy()
    df['normalized']=df.comment_text.str.lower().str.replace(r'[^a-z0-9]+',' ',regex=True).str.strip()
    # Only collapse identical text for the same known asset and review.
    df['asset_key']=df.apply(lambda r:r.asset_id or r.comment_id,axis=1)
    keys=['project_id','review_id','asset_key','normalized','category']
    unique=df.groupby(keys,dropna=False,sort=False).agg(original_ids=('comment_id',lambda x:', '.join(x)),comment_text=('comment_text','first')).reset_index()
    unique['issue']=unique.apply(lambda r: 'Retained door tagging' if r.category=='Door tagging' and re.search(r'retain|existing',r.normalized) else ('New door tag consistency' if r.category=='Door tagging' else r.category),axis=1)
    return unique

def save_decision(path,issue,decision,reason,reviewer,refs,ids,simulated=True):
    if not reason.strip() or not reviewer.strip(): raise ValueError('Reason and reviewer required')
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE IF NOT EXISTS decisions (id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, issue TEXT, decision TEXT, reason TEXT, reviewer TEXT, simulated INTEGER, refs TEXT, original_ids TEXT, status TEXT)')
        db.execute('INSERT INTO decisions(issue,decision,reason,reviewer,simulated,refs,original_ids,status) VALUES (?,?,?,?,?,?,?,?)',(issue,decision,reason,reviewer,int(simulated),json.dumps(refs),ids,'Draft'))

def decisions(path):
    if not Path(path).exists(): return pd.DataFrame()
    with sqlite3.connect(path) as db: return pd.read_sql_query('SELECT * FROM decisions ORDER BY id DESC',db)
