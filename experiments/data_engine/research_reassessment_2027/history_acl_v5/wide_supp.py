"""Replay secondary free replies. Keep novel answer checks isolated."""
from score4 import *
from recheck import same_type,decide
import csv,numpy as np
def save(f,data):
    with (W/(f+'.csv')).open('w') as fp:
        out=csv.DictWriter(fp,fieldnames=data[0].keys(),lineterminator='\n')
        out.writeheader();out.writerows(data)
def get(ph):
    tok,eos=tokenizer()
    d=Q/('qfit3-1' if ph=='exword0' else f'{ph}-1');gdev=ph=='exdev'
    gold=read(V.parent/'history_format_v2/private/C.gold') if gdev else read(B4/'N.gold')
    cases=[x for i,x in dev()] if gdev else read(B4/'N.cases')
    KEYS['e']='event'
    for job,t in read(d/'launch.json')['tasks'].items():
        if ph=='exword0' and t['base']!='s':continue
        if ph=='exword0':assert t['inference']==str(Q/'words0')
        for x,(h,ids,text) in zip(read(Path(t['inference'])),records4(d/job/'outputs'),strict=True):
            assert sha(dump(x))==h and tok.decode(ids,skip_special_tokens=True)==text and len(ids)<=96 and (ids[-1] in eos or len(ids)==96)
            y=gold[cases[x['i']]['source_id']]
            k=x.get('cond','grammar');o='e' if k=='novel' else x['cell'][2]
            m=score(text,o,y,ids[-1] not in eos)
            if o!='e':assert decide(text,y,o,ids[-1] in eos)==(m['M'],m['I'],m['Y'])
            yield dict(i=x['i'],arm=t['c'],cond=k,cell=x['cell'][:3],decl=same_type(text,KEYS[o],ids[-1] in eos) or '-',click=y['action']=='click',**m)
def gatecheck():
    r=list(get('exdev'))
    result=[]
    for arm in ('fixed','all_four'):
        for z in 'DH':
            a=[u for u in r if u['arm']==arm and u['cond']=='novel' and u['cell'][0]==z]
            v=sum(1-u['I'] for u in a);n=len(a);y=sum(u['Y'] for u in a)
            g=sum(u['Y']*u['click'] for u in a);k=sum(u['click'] for u in a)
            assert (n,k)==((200,145) if z=='D' else (400,290))
            result.append(dict(arm=arm,z=z,n=n,click=k,correct_click=g,valid=v,correct=y,pass_gate=v>=.95*n and y/n>=(315/600 if z=='D' else 716/1200)-.05 and g>=.3*k))
    put(W/'event_gate.json',dict(both=all(u['pass_gate'] for u in result),results=result),True)
def parse():
    allrows=[]
    for ph in ['exdev','excontrol','exgrammar','exword0','exword1']:
        rows0=list(get(ph));allrows.extend(rows0)
    put(Q/'extras.scores',dump(allrows),True)
def summarize():
    from stats5 import vectors
    data=read(Q/'extras.scores')
    keys=['M','Y','I','W','wrong','free']
    groups=collections.defaultdict(list);word=collections.defaultdict(list)
    n=read(W/'EXTRA_LOCK.json')['n']
    for s,c,f,h in read(Q/'s.scores'):
        if s==5101:
            for r in read(Q/f):
                if r['i']<n:data.append(dict(r,arm=c,cond='L1'))
    for x in data:
        a,k,c=x['arm'],x['cond'],x['cell']
        groups[a,k,c].append(x)
        if k in ('L1','L2','L3','L4','E1','E2','E3','E4','P'):word[a,k].append(x)
    lines=[]
    for (a,k,c),g in groups.items():
        lines.append(dict(arm=a,condition=k,cell=c,n=len(g),**{j:sum(r[j] for r in g) for j in keys}))
    save('extra_cells',lines)
    vs={k:vectors(g)[0] for k,g in word.items()}
    rng=np.random.default_rng(51011)
    w=rng.multinomial(n,np.full(n,1/n),20000)/n
    lines=[]
    for a in ('fixed','all_four'):
        for metric in ['K','K_same','T_M','H_M','T_Y','H_Y','T_I','T_W','T_wrong']:
            values={k:y[metric]*100 for (arm,k),y in vs.items() if arm==a}
            for label,nums in [('all','1234'),('held','234')]:
                values['E-L_'+label]=np.mean([values['E'+i]-values['L'+i] for i in nums],0)
            values['P-L1']=values['P']-values['L1']
            for k,x in values.items():
                lo,hi=np.quantile(w@x,[.025,.975]);lines.append(dict(arm=a,measure=metric,word=k,n=n,pp=x.mean(),lo=lo,hi=hi))
    save('word_effects',lines)
    lines=[]
    for (a,k,c),g in groups.items():
        if k in ('L1','L2','L3','L4','E1','E2','E3','E4','P','novel','empty'):continue
        b={r['i']:r for r in groups[a,'L1',c]}
        delta={j:np.array([r[j]-b[r['i']][j] for r in g]) for j in keys}
        lines.append(dict(arm=a,condition=k,cell=c,n=len(g),**{j:100*x.mean() for j,x in delta.items()}))
    save('control_changes',lines)
if __name__=='__main__':
    if sys.argv[1]=='dev':gatecheck()
    elif sys.argv[1]=='parse':parse()
    else:summarize()
