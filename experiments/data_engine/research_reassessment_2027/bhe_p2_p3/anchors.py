"""Drift against exact shared v9 anchors. No archived output enters a new factorial."""
from study import *
from measure import strict
from collections import Counter
def compare():
    from render9 import eval9
    root=Path(os.environ['SNAPSHOT'])
    assert digest(root/'scores.jsonl')==read(root/'scores.seal')['scores.jsonl']
    cases=read(D/'cases')['A'];truth=read(D/'references')['A']
    data=read(Q/'b.eval');models=read(D/'models')
    merged={}
    for filename in ('scores.jsonl','reused.jsonl'):
        for r in rows(root/filename):
            if r['panel']=='A' and r['cell'] in ('Q4','IN','OO','empty-O'):
                merged[r['model'],r['seed'],r['arm'],r['cell'],r['i']]=r
    out=[];pins={}
    for key,meta in models.items():
        m,s,a=key[0],int(key[1:5]),key[-1]
        folder=(A/meta['folder']).parent
        path=folder/'outputs';pins[key]=digest(path)
        counts={}
        for j,z in enumerate(rows(path)):
            if m=='q':
                old=data[j];assert sha(dump(old))==z[0]
                if old['folder']!='Q2':continue
                i,h,ids,text=old['i'],old['cell'],z[1],z[2]
                ends=ENDS
            else:
                i,h,ids,text=z
                ends=set(read(folder/'fit.json')['ends'])
            if h not in ('Q1','Q4','Q7','D'):continue
            new={'Q1':'OO','Q4':'Q4','Q7':'IN','D':'empty-O'}[h]
            if (m,s,a,new,i) not in merged:continue
            now=merged[m,s,a,new,i];gold=truth[cases[i]['source_id']]
            prev=strict(text,new,gold,ids[-1] not in ends,cross=True)
            c=counts.setdefault(h,Counter())
            c['n']+=1;c['different_suffix']+=int(now['output']!=sha(dump(ids)))
            for t in 'Y I A M E'.split():
                c['v9_'+t]+=prev[t];c['current_'+t]+=now[t];c['changed_'+t]+=int(prev[t]!=now[t])
        if m!='q':assert len(counts)==4
        for h,c in counts.items():
            assert c['n']<=400
            out.append(dict(model=m,arm=a,seed=s,anchor=h,comparison='P1' if m=='q' and h in ('Q4','Q7') else 'fresh',**c))
    put(root/'anchor_pins',pins);put(root/'anchors',out)
if __name__=='__main__':compare()
