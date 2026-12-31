"""Episode-linked transitions. Only release grouped counts."""
import pandas as pd
from itertools import product
from analysis import MET,POPS
def paired(df):
    groups={k:v.set_index(['seed','case'],verify_integrity=True).sort_index() for k,v in df.groupby(['run','decoder','template','arm'])}
    trans=[];overlap=[];episode=[]
    def compare(x,y,category):
        a,b=groups[x].align(groups[y],join='inner',axis=0)
        assert len(a)>0 and (a.group==b.group).all()
        z=pd.DataFrame(index=a.index)
        for u,v in product('IWY',repeat=2):z[u+'_to_'+v]=a[u]*b[v]
        z['decl_changes']=(a.decl!=b.decl).astype(int)
        z['operation_changes']=((a.decl!='-')&(b.decl!='-')&(a.decl!=b.decl)).astype(int)
        for m in MET:
            z[m+'_gained']=(1-a[m])*b[m];z[m+'_lost']=a[m]*(1-b[m])
        z['n']=1
        z['invalid_to_valid']=a.I*(1-b.I)
        z['invalid_to_match']=a.I*b.Y
        z['filtered_to_raw_changed']=(a.filtered!=b.Y).astype(int)
        z['agreement_changed']=(a.Y!=b.Y).astype(int)
        head=dict(kind=category,left='.'.join(x),right='.'.join(y))
        for pop,g in POPS.items():
            sub=z[a.group.isin(g)]
            if len(sub)!=8*sum(dict(named=41,other=262,none=97)[k] for k in g):continue
            by=sub.groupby('seed').sum().reset_index()
            trans.extend([dict(head,pop=pop,**r) for r in by.to_dict('records')])
            events=sub.groupby('case').sum()
            q=events.groupby(['Y_gained','Y_lost','I_gained','I_lost']).size()
            episode.extend([dict(head,pop=pop,gain=u,loss=v,invalid_gain=j,invalid_loss=k,episodes=int(n)) for (u,v,j,k),n in q.items()])
    for run,d,h,a in sorted(groups):
        if a=='S':compare((run,d,h,'S'),(run,d,h,'Z'),'arm')
        if run=='GR' and d=='F':
            compare((run,d,h,a),(run,'G',h,a),'decoder')
            compare(('V9','F',h,a),(run,d,h,a),'archive')
            if a=='S':
                x,y,z=[groups[run,m,h,k] for k,m in ['SF','ZF','SG']]
                assert x.index.equals(y.index) and x.index.equals(z.index)
                for end,src,l,r in [('failure_match',1-x.Y,y.Y,z.Y),('invalid_match',x.I,y.Y,z.Y),('invalid_valid',x.I,1-y.I,1-z.I)]:
                    vals=pd.DataFrame(dict(both=src*l*r,bhe_only=src*l*(1-r),grammar_only=src*(1-l)*r,neither=src*(1-l)*(1-r),n=src))
                    for pop,g in POPS.items():
                        for row in vals[x.group.isin(g)].groupby('seed').sum().reset_index().to_dict('records'):
                            overlap.append(dict(template=h,pop=pop,endpoint=end,**row))
        if run=='P1' and h in ['R','N','Q4','IN']:
            prev=('RN','F',h,a) if h in ['R','N'] else ('GR','F','Q7' if h=='IN' else h,a)
            compare(prev,(run,d,h,a),'repeat')
    for a in 'SZ':
        if ('P1','F','R',a) in groups:
            for h,k in [('R','Q4'),('R','TJ'),('R','TP'),('R','N'),('Q4','TJ'),('Q4','TP'),('TJ','TP'),('TJ','N'),('TP','N'),('Q4','N'),('R','IN'),('R','OUT'),('IN','OUT')]:
                compare(('P1','F',h,a),('P1','F',k,a),'format')
        if ('RN','F','R',a) in groups:
            compare(('RN','F','R',a),('RN','F','N',a),'format')
            for h,k in product(['Q4','Q7'],['R','N']):
                for r in ['GR','V9']:compare((r,'F',h,a),('RN','F',k,a),'cross_run')
    return pd.DataFrame(trans),pd.DataFrame(episode),pd.DataFrame(overlap)
