"""Input definitions shared by isolated workers and the live controller."""
from v3 import *
V2=F.parent/'history_format_v2'
PROBES=('P1','P2','M')
PHASES=(*PROBES,'E','G','O')
def policies(ph):return SEEDS[:2] if ph=='G' else SEEDS
def adapter(ph,s):return A/f'runs/goal_seed{s}/checkpoint-02000' if ph=='G' else CP(s)
def cohort(ph):return 'E' if ph=='G' else ph
def nine(ph):return False
def system(ph):return T.SYSTEM
def pick(v):
    h=[a['action'] for a in v['history']]
    types=['click','open_app','scroll','type','long_press']
    keys=[i for i in reversed(range(len(h))) if h[i] in types]
    if len(set(h[i] for i in keys))<2:return
    i=keys[0];j=next(j for j in keys if h[j]!=h[i])
    absent=min(set(types)-set(h),key=lambda a:sha('absent-3|'+a+'|'+v['source_id']))
    return dict(p=h[i],q=h[j],r=absent,recent=i,older=j,last=i==len(h)-1,repeat=h.count(h[i])>1 or h.count(h[j])>1)
def eligible(c):
    vs=read(V2/'private/C.cases' if c.startswith('P') else P/'E.cases')
    return sorted((v for v in vs if pick(v)),key=lambda v:sha('acl3-crossover|'+v['source_id']))
def sample(ph):
    return eligible(ph)[:68 if ph.startswith('P') else 166]
def cross(v,a,space):
    d=pick(v)
    h=[dict(x) if a[0]=='H' else dict(action=x['action']) for x in v['history']]
    k=d['older' if a[1]=='X' else 'recent']
    h[k]={'kind' if z=='action' else z:y for z,y in h[k].items()}
    text=prompt(v['goal'],'I2',h)
    if not space:return text
    r=[]
    for i,z in enumerate(h):
        line=T.dumps(z)
        field='kind' if 'kind' in z else 'action'
        needle=T.dumps({field:z[field]})[1:-1]
        assert line.count(needle)==1
        u=line.replace(needle,needle+' ',1)
        assert json.loads(u)==z
        r.append((f'{i+1}. '+line,f'{i+1}. '+u))
    assert text.count('\n'.join(x for x,y in r))==1
    return text.replace('\n'.join(x for x,y in r),'\n'.join(y for x,y in r))
def make(c):
    xs=read(P/f'{c}.cases');out=[]
    for i,x in enumerate(xs):
        for a in (('TX','TZ','HX','HZ') if c in PROBES else C_ARMS):
            txt=cross(x,a,c=='P2') if c in PROBES else ctext(x,a)
            out.append(dict(id=key(0,a,x['source_id']),arm=a,index=i,sha=x['sha'],path=x['path'],text=txt))
    assert len({x['id'] for x in out})==len(out)>0
    return out
def suffix(tok,z,queries):
    dec=lambda ids:tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
    prefix=dec(z['ids']);assert prefix.endswith('<|im_start|>assistant\n')
    out={}
    for role in 'pqr':
        stem='{"action":"'+queries[role]+'"'
        texts=[stem+'}',stem+',"']
        ids=[tok.encode(t,add_special_tokens=False) for t in texts]
        for t,u in zip(texts,ids):
            assert dec(u)==t and tok.encode(prefix+t,add_special_tokens=False)==z['ids']+u and dec(z['ids']+u)==prefix+t
            assert not set(tok.all_special_ids)&set(u)
        j=next(k for k,(x,y) in enumerate(zip(*ids)) if x!=y)
        # Exact for this tokenizer only. Halt instead of dropping a multi-token tail.
        assert len(ids[0])==len(ids[1])==j+1
        out[role]=dict(type=queries[role],common=ids[0][:j],tails=[u[j:] for u in ids])
    return out
def groups(ph,s,b):
    assert s in policies(ph) and ph not in PROBES
    return [b[i:i+28] for i in range(0,len(b),28)]
def fixture(ph):return 6 if ph in PROBES else 0
def count(ph):return len(policies(ph))*(len(read(P/f'{cohort(ph)}.cases'))*(24 if ph in PROBES else 7)+fixture(ph))
def jobname(ph,k,s):return f'acl3_{ph}_{k}_{s}'
def jobs(ph,k):
    assert ph in PHASES and k in (1,2)
    spec=oldspec('B3')
    spec['jobs']=spec['jobs'][:len(policies(ph))]
    spec['max_parallel']=len(spec['jobs'])
    for z in spec['jobs']:
        s=z['argv'][-1]
        z['name']=jobname(ph,k,s)
        z['argv'][2:]=[str(F/'decode.py'),ph,str(k),s]
        z['env'].update(PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True',PYTHONDONTWRITEBYTECODE='1')
        z['timeout_seconds']=1800
    spec['lease_timeout_seconds']=2400
    return spec
def attempt_dir(ph,k):return P/f'{ph}-{k}'
def proof(ph):
    v=read(P/f'{ph}.verified')
    d=attempt_dir(ph,v['attempt'])
    assert all(digest(d/k)==h for k,h in v['hashes'].items()) and read(d/'audit.json')['verified']
    return d
def permit(ph):
    assert ph in PHASES and not read(V2/'gate_dev_v2.json')['pass'] and not read(ARCH/'gate_dev.json')['pass']
    assert read(P/'control/start.json')['deadline_unix']>time.time()
    manifest=read(P/('go.json' if ph in ('P1','P2') else 'locked.json'))
    f=F/manifest['manifest']
    assert digest(f)==manifest['digest'] and ph in read(f)['phases']
    assert digest(F/'decode.py')==read(f)['files'][str((F/'decode.py').relative_to(ROOT))]
def inputs(c):
    if c in PROBES:put(P/f'{c}.cases',sample(c),True)
    put(P/f'{c}.req',make(c),True)
    for ph in (['E','G'] if c=='E' else [c]):
        for k in (1,2):put(P/f'{ph}-{k}.spec',jobs(ph,k),True)
if __name__=='__main__':
    for c in sys.argv[1:]:inputs(c);log(c,count(c))
