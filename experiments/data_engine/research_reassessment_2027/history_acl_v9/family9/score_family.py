"""Score development and replication outputs independently of training."""
from records9 import *
from score9 import measure,unique,invalid,needs
from gates9 import field_gate,agreement_gate

from analysis9 import decide
from independent import assess
import pandas as pd
def invert(raw,x,smol):
    if not smol:return raw,False
    try:v=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
    except (ValueError,RecursionError):return raw,False
    if not isinstance(v,dict) or not {'x','y'}<=v.keys():return raw,False
    try:pt=Frame.fit(x['size']).point(v['x'],v['y'],True)
    except (ValueError,OverflowError):return raw,False
    if pt is None:return raw,True
    return T.dumps(dict(v,x=pt[0],y=pt[1])),False
def scores(path,t):
    data=read(DIR/'train')
    key=t['model']
    pilot=t['arm']=='pilot'
    smol=key=='s'
    plan=read(DIR/'pilot.plan') if pilot else read(DIR/f"{t['seed']}.plan")['parent' if t['arm']=='parent' else 'rows']
    with (path/'exposures').open() as f:
        for j,(idx,line) in enumerate(zip(plan,f,strict=True)):
            text,target,x=item(data,j,idx,t['arm'],t['seed'],smol)
            assert json.loads(line)==[j,idx[0],x['sha'],sha(text),sha(target)]
    del data
    cp=path/'adapter'
    assert all(digest(cp/f)==v for f,v in read(cp/'digest.json').items())
    if not t['r']:return
    cases=read(DIR/('dev' if pilot else 'rep'))
    gold=read(V.parent/'history_format_v2/private/C.gold' if pilot else Q/'Q2.gold')
    ends=read(path/'fit.json')['ends']
    rows=[]
    spec=[(i,c)for i in range(len(cases)) for c in (PILOT if pilot else REPL)]
    with (path/'outputs').open() as f:
        for pair,line in zip(spec,f,strict=True):
            i,c,ids,raw=json.loads(line)
            assert (i,c)==pair and 0<len(ids)<=96 and not set(ids[:-1])&set(ends)
            cap=ids[-1] not in ends
            assert not cap or len(ids)==96
            x=cases[i]
            text,padded=invert(raw,x,smol)
            o=prompt(x,c,smol)[1]
            y=gold[x['source_id']]
            z=measure(text,o,y,cap)
            chk=assess(text,o,y,not cap)
            assert all(z[k]==v for k,v in chk.items() if k!='click')
            filtered=z['Y']
            if z['extra']:
                obj=json.loads(text,object_pairs_hook=unique,parse_constant=invalid)
                declared=obj[KEYS[o]]
                allowed={KEYS[o]}|needs.get(declared,set())
                filtered=measure(T.dumps({k:v for k,v in obj.items() if k in allowed}),o,y,False)['Y']
            if padded and z['decl'] in ('click','long_press'):
                z['Y']=0;z['W']=1-z['I'];filtered=0
            rows.append(dict(seed=t['seed'],arm=t['arm'],i=i,cell=c,click=int(y['action']=='click'),filtered=filtered,**z))
    assert len(rows)==t['r']
    put(path/'scores',dump(rows),True)
    return pd.DataFrame(rows)
def gate(df):
    rows=[]
    for form in 'DH':
        for o in 'ak':
            z=df[(df.cell.str[0]==form)&(df.cell.str[-1]==o)]
            rows.append(dict(form=form,key=o,n=len(z),valid=int(len(z)-z.I.sum()),agreement=int(z.Y.sum()),
                             hits=int((z.Y*z.click).sum()),clicks=int(z.click.sum())))
    h=df[df.cell.str.startswith('H')]
    def entry(c,k):
        q=df[df.cell==c]
        assert len(q)==200
        return int(q[k].sum()),len(q)
    m,e=entry('Q3','M'),entry('Q7','extra')
    return dict(field=field_gate(complete=(int(len(h)-h.I.sum()),len(h)),shortened=m,status=e),
                agreement=agreement_gate(rows),shortened=m,status=e,cells=rows)
def report(key,folders,ability):
    rows=[]
    for folder in folders:
        df=pd.DataFrame(read(folder/'scores'))
        for c,z in df.groupby('cell'):
            rows.append(dict(seed=int(z.seed.iloc[0]),arm=z.arm.iloc[0],cell=c,n=len(z),
                    **{k:int(z[k].sum()) for k in ['I','M','Y','extra','filtered','wait','A']}))
    counts=pd.DataFrame(rows)
    counts.to_csv(W/f'family_{key}_counts.csv',index=False)
    result=decide(counts,key)
    if not ability or key=='s':result.pop('preservation')
    put(W/f'family_{key}_decision.json',result,True)
    return result['dissociation']
