"""Exploratory only. Cross seed resampling with whole clusters of R episodes."""
from pathlib import Path
import csv,json
import numpy as np
D=Path(__file__).resolve().parents[1]
Q=D/'private'
def load(f):return json.loads(f.read_bytes())
def main():
    x=np.zeros((10,277,2),dtype=int)
    n=np.zeros((10,277,2,2),dtype=int)
    for f in sorted(Q.glob('*-1/launch.json')):
        for name,t in load(f)['tasks'].items():
            if not t['n'] or t['c'] not in ('mixed','complete'):continue
            s=t['seed']-5106
            arm=int(t['c']=='mixed')
            for r in load(f.parent/name/'scores'):
                if r['panel']!='R':continue
                c=r['cell']
                if c in ('Teep','Tkep'):j=0
                elif c[0]=='H':j=1
                else:continue
                i=r['i']
                n[s,i,j,arm]+=1
                x[s,i,j]+=(2*arm-1)*r['MY'[j]]
    assert (n[:,:,0]==2).all() and (n[:,:,1]==6).all()
    assert list(x.sum(axis=(0,1)))==[-188,-43]
    g=load(D.parent/'history_acl_v6/private/R.groups')
    assert len(g)==277
    rng=np.random.default_rng(701215)
    rows=[]
    for label,keys in [('episode',list(range(277))),('apps',[json.dumps(z[0]) for z in g]),('template',[z[1] for z in g])]:
        groups,idx=np.unique(keys,return_inverse=True)
        m=len(groups)
        cluster=np.eye(m)[idx]
        B=20000
        seed=rng.multinomial(10,[.1]*10,size=B)/10
        w=rng.multinomial(m,[1/m]*m,size=B)
        total=w@cluster.sum(axis=0)
        for j,k in enumerate(('joint_M','H_Y')):
            y=x[:,:,j]*100/[2,6][j]
            z=np.einsum('bi,bi->b',seed@(y@cluster),w)/total
            lo,hi=np.quantile(z,[.025,.975])
            rows.append(dict(unit=label,groups=m,outcome=k,pp=y.mean(),lo=lo,hi=hi))
            print(label,m,k,round(lo,3),round(hi,3))
    with (D/'sensitivity.csv').open('w') as fp:
        a=csv.DictWriter(fp,fieldnames=rows[0],lineterminator='\n')
        a.writeheader()
        a.writerows(rows)
if __name__=='__main__':main()
