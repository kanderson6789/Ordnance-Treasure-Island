from openpyxl import load_workbook, Workbook
from io import BytesIO
HEADERS=['ID','Type','Question','A','B','C','D','Correct','Publication','Location','Explanation']
def validate(values):
    r=[str(v).strip() if v is not None else '' for v in values]
    if len(r)!=11: raise ValueError('Expected 11 columns')
    r[1]=r[1].upper(); r[7]=r[7].upper()
    if not all(r[i] for i in (2,3,4,7,8,9)): raise ValueError('Missing question, answers, key or reference')
    if r[1]=='MCQ' and all(r[3:7]) and r[7] in 'ABCD' and len(r[7])==1: pass
    elif r[1]=='TF' and [x.lower() for x in r[3:5]]==['true','false'] and not any(r[5:7]) and r[7] in ('A','B'): pass
    else: raise ValueError('Invalid question type, options or answer key')
    return r

def read_questions(source):
    w=load_workbook(source,read_only=True,data_only=True)
    try:
        rows=iter(w['Question Bank'].values)
        if list(next(rows))[:11]!=HEADERS: raise ValueError('Question Bank headers must match template')
        result=[]
        for i,row in enumerate(rows,2):
            if not any(row): continue
            try: result.append(validate(row[:11]))
            except ValueError as e: raise ValueError(f'Row {i}: {e}') from e
        return result
    finally: w.close()

def export_questions(rows):
    w=Workbook(); s=w.active; s.title='Question Bank'; s.append(HEADERS)
    for row in rows:
        s.append(row)
        for c in s[s.max_row]:
            if isinstance(c.value,str): c.data_type='s'
    s.freeze_panes='D2'; s.auto_filter.ref=s.dimensions
    b=BytesIO(); w.save(b); return b.getvalue()
