"""Generate private, gold-free records from approved train and development pools only."""
from backend import W,Frame,Image
from render9 import *
from plans9 import schedules
DIR=Q/'family'
ARMS='HTIZS'
PILOT=['Da','Dk','Haa','Hak','Hka','Hkk','Q3','Q7']
REPL='Q1 Q3 Q4 Q6 Q7 Q8 XT D'.split()
def inputs():
    DIR.mkdir(exist_ok=True)
    xs=trainset()
    data=read(W.parent/'history_acl_v7/private/training')
    strata={i:(len(xs[i]['history']),xs[i]['target']['action']) for i,u in enumerate(data) if u}
    assert len(strata)==3999
    plan=schedules(strata,5124)[0][:3200]
    put(DIR/'pilot.plan',dump(plan),True)
    def strip(x):
        p=ROOT/x['path']
        with Image.open(p) as im:wh=im.size
        return dict(path=x['path'],sha=x['sha'],goal=x['goal'],history=x['history'],size=wh,source_id=x['source_id'])
    tr=[]
    for i,x in enumerate(xs):
        if i not in strata:tr.append(None);continue
        tr.append(dict(strip(x),target=x['target']))
    put(DIR/'train',dump(tr),True)
    put(DIR/'dev',dump([strip(x) for _,x in dev()]),True)
    put(DIR/'rep',dump([strip(x) for x in read(Q/'Q2.cases')]),True)
    for seed in range(5116,5122):
        full,rows=schedules(strata,seed)
        frozen=read(Q/f'{seed}.plans')
        assert full==frozen['full']
        for c in ARMS:
            assert [i for i,k in frozen[c]]==[i for i,k,_ in rows]
        put(DIR/f'{seed}.plan',dump(dict(parent=full[:6000],rows=rows)),True)
    log('family records sealed')
def transform(x,smol):
    if not smol:return x
    frame=Frame.fit(x['size'])
    return dict(x,history=[frame.encode(r) for r in x['history']])
def item(data,j,idx,c,seed,smol):
    if len(idx)==2:i,k=idx;alter=False
    else:i,k,alter=idx
    x=transform(data[i],smol)
    text=render9(x,c if alter else 'H',*k,sha(f'v8train|{seed}|{j}'))
    y=x['target']
    if smol:y=Frame.fit(x['size']).encode(y)
    target=T.dumps(rename(y,k[1]))
    return text,target,x
def prompt(x,c,smol):
    x=transform(x,smol)
    if c in ('Da','Dk'):return render(x,'D-'+c[1]+'b'),c[1]
    if c.startswith('H'):return render(x,c+'b'),c[2]
    return eval9(x,c,'V4_PLACEHOLDER'),CELLS[c][2]
if __name__=='__main__':inputs()
