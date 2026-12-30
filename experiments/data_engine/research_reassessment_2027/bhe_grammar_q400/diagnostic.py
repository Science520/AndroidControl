"""Describe where raw matches change and which prompts contribute, on paired rows."""
from core import *
from collections import Counter,defaultdict
import csv,io
def save(name,rows):
    f=io.StringIO()
    w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
    w.writeheader();w.writerows(rows);put(O/name,f.getvalue())
def report():
    assert digest(D/'scored.jsonl')==read(O/'scoring.json')['scored']
    by=defaultdict(dict)
    for l in (D/'scored.jsonl').open():
        z=json.loads(l)
        by[z['seed'],z['cell'],z['i']][z['arm']+z['mode']]=z
    assert len(by)==16000
    output=[];decomp=[]
    for fam,cells in list(FAM.items())+[(c,[c]) for c in CEL]:
        group=[u for (s,c,i),u in by.items() if c in cells]
        assert len(group)==3200*len(cells)
        metrics='Y A I W M extra filtered truncated wrong'.split()
        totals={}
        for k in ['SF','SG','ZF','ZG']:
            v={m:sum(u[k][m] for u in group) for m in metrics}
            totals[k]=v
            output.append(dict(panel=fam,condition=k,n=len(group),**v,Y_pct=100*v['Y']/len(group)))
        for k,j in [('SF','SG'),('ZF','ZG'),('SG','ZG')]:
            counts=Counter()
            for u in group:
                l,r=u[k],u[j]
                counts.update(dict(won_same_op=int(l['Y']<r['Y'] and l['decl']==r['decl']),
                    lost_same_op=int(l['Y']>r['Y'] and l['decl']==r['decl']),
                    won_diff_op=int(l['Y']<r['Y'] and l['decl']!=r['decl']),
                    lost_diff_op=int(l['Y']>r['Y'] and l['decl']!=r['decl']),
                    filtered_vs_raw_mismatch=int(l['filtered']!=r['Y'])))
            decomp.append(dict(panel=fam,pair=k+'_'+j,n=len(group),**counts))
    save('panel_totals.csv',output);save('operation_breakdown.csv',decomp)
    log('paired trial diagnostics',len(output),len(decomp))
if __name__=='__main__':report()
