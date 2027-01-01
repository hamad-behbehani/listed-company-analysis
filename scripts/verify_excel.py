"""Recalculate the workbook in LibreOffice and compare every formula result with Python."""
import sys,json,subprocess,pathlib,tempfile; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'src'))
from lca.pipeline import run,DATA
from lca import excel
from openpyxl import load_workbook
r,_=run(); out=pathlib.Path(tempfile.mkdtemp())
refs,vals=excel.build(r,out/'a.xlsx',json.loads((DATA/'valuation.json').read_text()))
subprocess.run(['soffice','--headless','--convert-to','xlsx','--outdir',str(out/'calc'),str(out/'a.xlsx')],check=True,capture_output=True)
wb=load_workbook(out/'calc'/'a.xlsx',data_only=True)
err=[(w.title,c.coordinate,c.value) for w in wb for row in w.iter_rows() for c in row if isinstance(c.value,str) and c.value.startswith(('#','Err:'))]
print('errors',len(err),err[:8]); n=bad=0
for cid,c in r['companies'].items():
    ws=wb[excel.NAMES[cid]]; ref=refs[cid]
    for y,m in c['metrics'].items():
        for k,row in ref['calc'].items():
            v=ws[f"{ref['cols'][y]}{row}"].value; p=m.get(k, m['m_parts'].get(k, m['z_parts'].get(k)))
            if v in('n/a','n/m'): assert p is None or k in m['m_parts'] or k=='TATA',(cid,y,k,p); continue
            n+=1
            if abs(float(v)-float(p))>1e-6*max(1,abs(p)): bad+=1; print(cid,y,k,v,p)
    for s,a in vals[cid].items():
        n+=1; v=wb[excel.NAMES[cid]+'_DCF'][a].value; p=c['valuation']['scenarios'][s]['per_share'] if s in c['valuation']['scenarios'] else next(x['value'] for x in c['alternatives'] if x['label']==s)
        if abs(v-p)>1e-6*max(1,abs(p)): bad+=1; print(cid,s,v,p)
    j='CDEF'[list(r['companies']).index(cid)]; sc=wb['Scores']
    for i,a in enumerate(r['axes']):
        n+=1
        if abs(sc[f'{j}{5+i}'].value-c['scores'][a])>1e-6: bad+=1; print(cid,a,sc[f'{j}{5+i}'].value,c['scores'][a])
    print(cid,sc[f'{j}11'].value,sc[f'{j}12'].value,c['verdict'],sc[f'{j}21'].value)
print(n,'compared',bad,'bad'); w=wb['Enron test']; print([w.cell(x,2).value for x in range(30,33)])
