"""Only the registered v5 controller may execute GPU tasks. No resubmission."""
from live_route import *
K=W.parent/'history_acl_v8/private'
def adapters():
    result=[]
    for p in sorted(K.glob('c*-1/launch.json')):
        if not p.parent.name.startswith(('cref','cfit')):continue
        assert read(p.parent/'audit.json')['success']
        for j,t in read(p)['tasks'].items():
            cp=p.parent/j/'3000' if t['n'] else ROOT/t['adapter']
            assert (cp/'adapter_model.safetensors').is_file()
            result.append((t['seed'],t['c'],cp))
    assert len(result)==50 and len({(s,a) for s,a,p in result})==50
    for seed in (413,414):
        result.append((seed,'smol',K/f'dpilot{seed}-1'/f'acl8_dpilot{seed}_1_0'/str(800 if seed==413 else 850)))
    return sorted(result,key=lambda x:(x[1]=='complete',x[1],x[0]))
def waves():
    old=adapters()
    # Keep the longer grammar tasks together. The two stored pilots share a wave.
    old=old[:40]+old[-10:]+old[40:42]
    assert len({(s,a)for s,a,p in old})==52
    for i in range(0,len(old),4):
        tasks=[]
        for gpu,(seed,c,p) in enumerate(old[i:i+4]):
            full=c=='complete'
            smol=c=='smol'
            inp=Q/('smol.eval' if smol else 'af.eval' if full else 'a.eval')
            blocks=[[0,2280,8]]+([[2280,4275,8]] if full else [])
            tasks.append(dict(gpu=gpu,seed=seed,c=c,n=0,r=600 if smol else 4275 if full else 2280,
                         inference=str(inp),base='s',adapter=str(p.relative_to(ROOT)),
                         worker='oldsmol9.py' if smol else 'worker9.py',blocks=blocks))
        yield 'a%02d'%(i//4),tasks,2900 if any(x['c']=='complete' for x in tasks) else 1330
    for i in range(2):
        yield 'bp%d'%i,[dict(gpu=g,seed=5116+4*i+g,c='parent',n=6000,r=0,inference=None,
                              base='s',worker='worker9.py') for g in range(4)],3300
    for i in range(16):
        tasks=[]
        for g in range(4):
            j=4*i+g
            s=5116+j%8
            h=(s-5116)//4
            cp=Q/f'bp{h}-1'/f'acl9_bp{h}_1_{g}'/'1500'
            arm=['H','T','I','Z','S','Sw','So','SC'][j//8]
            tasks.append(dict(gpu=g,seed=s,c=arm,n=6000,r=4432,base='s',inference=str(Q/'b.eval'),
                              fork=str(cp.relative_to(ROOT)),worker='worker9.py',blocks=[[0,4432,8]]))
        yield 'bc%02d'%i,tasks,4600

def inventory():
    files=[W/f for f in '''AUTHORIZATION.md LOCK9.md Q2_inventory.json Q2_episodes.sha256 protocol9.md
          assets9.json PANEL_Q2.md theory9.md'''.split()]
    files.extend(W.glob('*.py'))
    files.extend(W.glob('*.sh'))
    files.extend(Q.glob('*.eval'))
    for seed in range(5116,5124):
        files.extend(Q/f'{seed}.{suffix}' for suffix in ['plans','train'])
    for path,folder in [(Q,'Q2'),(K,'Q'),(V.parent/'history_format_v2/private','C')]:
        files.extend(path/(folder+'.'+s) for s in ['cases','gold'])
    files.extend([Q/'Q2.groups',Q/'Q2.index',K/'Q.groups',K/'Q.index',B4/'train.index',B4/'dev.index'])
    for _,_,cp in adapters():
        files.extend(cp/k for k in ['adapter_model.safetensors','adapter_config.json'])
    for d in [BASE,K/'smol']:
        files.extend(p for p in d.iterdir() if p.suffix in ('.json','.txt','.safetensors'))
    return sorted(set(files))
def freeze():
    assert allocation()==read(V/'private/allocation.json')
    assert all(int((Q/(k+'.exit')).read_text())==0 for k in ['tests','inputs','panel','plans','fetch'])
    a=list(waves())
    for stage,expected in [('a',(135150,0)),('b',(283648,432000))]:
        tasks=[x for name,ps,_ in a if name.startswith(stage) for x in ps]
        assert tuple(sum(z[k] for z in tasks)for k in ['r','n'])==expected
        log('planned',stage,len(tasks),expected)
    put(Q/'schedule.json',a,True)
    import hashlib
    def stream(p):
        with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
    h={os.path.relpath(p,W):stream(p) for p in inventory()+[Q/'schedule.json']}
    put(W/'manifest9.json',h,True)
    log('pinned',len(h))
def validate():
    h=read(W/'manifest9.json')
    for k,v in h.items():
        import hashlib
        with (W/k).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==v,k
    assert not subprocess.check_output(['git','diff','HEAD','--',str(W)],cwd=ROOT)
    assert read(Q/'schedule.json')==json.loads(dump(list(waves())))
def verify(d):
    assert read(d/'audit.json')['success']
    for j,t in read(d/'launch.json')['tasks'].items():
        p=d/j
        if t['r']:assert sum(1 for _ in records(p/'outputs'))==t['r']
        if not t['n']:continue
        info=read(p/'fit.json')
        plan=read(Q/(str(t['seed'])+'.plans'))[t['c']]
        data=read(Q/(str(t['seed'])+'.train'))
        assert len(plan)==t['n']==info['exposures']==4*info['steps']
        for r,((i,k),v) in enumerate(zip(plan,records(p/'exposures'),strict=True)):
            z=data[i];a,b=z['entries'][k]
            assert v==[r//4+1,i,k,sha(dump(a)),sha(dump(b)),z['pixels'],len(a),len(b)]
        cp=p/('1500' if t['c']=='parent' else '3000')
        assert all(digest(cp/k)==h for k,h in read(cp/'manifest.json').items())
def execute():
    validate()
    assert not totals()
    sealed=read(W/'manifest9.json')
    for prefix in 'ab':
        names=[]
        for ph,ps,seconds in waves():
            if not ph.startswith(prefix):continue
            for f,v in sealed.items():
                if not (f.endswith('.safetensors') or f.endswith('.train')):assert digest(W/f)==v,f
            check()
            d=run(ph,ps,seconds)
            verify(d)
            names.append(d.name)
        subprocess.run(['bash',W/'offline9.sh','parse9.py',*names],check=True)
        subprocess.run([sys.executable,'-B',W/'analysis9.py',prefix],check=True)
        if prefix=='b':subprocess.run([sys.executable,'-B',W/'analysis9.py','check'],check=True)
        if prefix=='b':subprocess.run([sys.executable,'-B',W/'bootstrap9.py'],check=True)
        log('settled',prefix)
    put(Q/'finish.json',dict(state='DONE'),True)
if __name__=='__main__':
    if sys.argv[1]=='freeze':freeze()
    elif sys.argv[1]=='execute':
        try:execute()
        except BaseException:
            stop.touch()
            raise
