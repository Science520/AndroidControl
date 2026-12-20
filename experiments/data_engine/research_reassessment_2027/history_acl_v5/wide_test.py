"""Check real task assignments and build isolated job specs without making a lease."""
from wide_batch import *
import wide_batch as batch, wide_dispatch as dispatch, extras
from unittest.mock import patch
import tempfile
def test():
    sealed(W/'TRAIN_LOCK_q.json')
    seq=fitlist('q',5)
    cp={}
    for i in range(3):
        d=Q/f'qfit{i}-1'
        tasks=read(d/'launch.json')['tasks']
        expect=[plan((j+i)%3,s,arm,15996,'gate','q') for j,(s,arm) in enumerate(seq[3*i:3*i+3])]
        assert list(tasks.values())==sorted(expect,key=lambda t:t['gpu'])
        for j,t in tasks.items():
            if i==0:cp[t['seed'],t['c']]=str((d/j/'3999').relative_to(ROOT))
    with tempfile.TemporaryDirectory(dir=Q) as tmp:
        local=Path(tmp)
        init=local/'status'
        put(init,dict(holders_ok=True,cleanup_verified=True))
        for key in keys:(local/('w'+key)).symlink_to(Q/('w'+key))
        for k in ['s.completed','controls','noveldev','novel','empty']:(local/k).symlink_to(Q/k)
        for s in [501,502,5105]:
            (local/f'{s}.plans').symlink_to(Q/f'{s}.plans')
        with patch.object(dispatch,'Q',local),patch.object(dispatch,'status',init),patch.object(batch,'Q',local),patch.object(extras,'Q',local):
            # extras.model resolves the original, already checked 3B adapters.
            ext=batch.wording()
            sealed(ext)
            ps=mixed(seq)
            assert [(p['base'],p['gpu']) for p in ps]==[('q',0),('s',1),('s',2),('t',3)]
            dispatch.launch('qfit3',ps,20500,extra=[ext])
            md=read(local/'dispatch.qfit3-1.json')
            assert md['train']==19196
            assert all(digest(W/k)==v for k,v in md['hashes'].items())
            spec=read(local/'qfit3-1.spec')
            assert len(spec['jobs'])==spec['max_parallel']==4
            assert all(j['gpu_index']==i and j['memory_gib']==40 and Path(j['argv'][0]).is_file() for i,j in enumerate(spec['jobs']))
            print('mixed spec',[(j['gpu_index'],Path(j['argv'][2]).name) for j in spec['jobs']])
            assert sum(v[1] for v in totals().values())+32+19196+3400==499608
            try:dispatch.launch('extra',ps,20500)
            except AssertionError:pass
            else:raise ValueError('duplicate dispatch not refused')
        ev=list(evalplans(seq,dict.fromkeys(seq,next(iter(cp.values())))))
        assert [(p['seed'],p['c']) for _,a in ev for p in a]==seq
        assert [len({p['gpu'] for p in a})for _,a in ev]==[4,4,2]
        assert sum(p['r'] for _,a in ev for p in a)==56200
    print('PASS 10 adapters, 4+4+2 evaluation, no duplicate dispatch, maximum 499608 exposures')
if __name__=='__main__':
    # Within the temporary directory, allocate words using real frozen inputs only.
    with tempfile.TemporaryDirectory(dir=Q) as staging:
        # Override the lock writer so that test artifacts stay out of the live workspace.
        def seal_temp(fn,files,**kw):
            f=Path(staging)/(fn+'.json')
            put(f,dict(hashes={os.path.relpath(x,W):digest(x) for x in files},**kw),True)
            return f
        original=read
        def read_temp(path):
            p=Path(path)
            if not p.exists() and p.parent==batch.Q and p.name.startswith('w'):
                p=Q/p.name
            return original(p)
        with patch.object(batch,'seal',seal_temp),patch.object(batch,'read',read_temp):
            test()
