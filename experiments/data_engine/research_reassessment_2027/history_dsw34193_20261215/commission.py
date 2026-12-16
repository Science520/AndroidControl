"""Commission only the verified new assignment. No signalling or interruption of run.py."""
import sys,os,json,subprocess,hashlib,time,datetime,shutil
from pathlib import Path
import pynvml as nv
n=Path(__file__).resolve().parent
j=n/'private'
s=j/'site'
v=s/'experiments/gui_factory/resource_manager/v5_selective'
sys.path.insert(0,str(v))
import selective as m
read=lambda f:json.loads(f.read_text())
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def main():
    assert __debug__ and not any(k in os.environ for k in ('CUDA_VISIBLE_DEVICES','NVIDIA_VISIBLE_DEVICES','GUI_GPU_LEASE','SELECTIVE_FAKE_DIR','SELECTIVE_FAST','SELECTIVE_GRACE','PYTHONOPTIMIZE'))
    old=read(j/'current.json')
    b=m.Live()
    env={k:os.environ[k] for k in ('HOME','USER','PATH','LANG','LD_LIBRARY_PATH','CONDA_PREFIX','LIBRARY_PATH') if k in os.environ}
    env.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    a=s/'scripts/gpu_utilization_supplement.py'
    hb=s/'reports/spatial_translation/gpu_utilization_supplement.json'
    argv=[str(Path(sys.executable).resolve()),'-Bu','scripts/gpu_utilization_supplement.py']
    assert not m.h3.REGISTRY.exists() and not hb.exists()
    assert not m.h3.matching(dict(argv=argv))
    compile(a.read_text(),str(a),'exec')
    nv.nvmlInit()
    with b.exclusive(), b.holder_lock():
        assert read(b.registry)=={}
        assert m.v3.alive(old['supervisor'])
        parent=Path('/proc')/str(old['supervisor']['pid'])
        assert parent.stat().st_uid==os.getuid()
        assert (parent/'cmdline').read_bytes().decode().split('\0')[:-1]==old['cmdline']==['python3','run.py']
        assert sha(parent/'cwd/run.py')==old['script_hash']
        assert nv.nvmlDeviceGetCount()==4
        handles=[nv.nvmlDeviceGetHandleByIndex(i) for i in range(4)]
        def snapshot():
            return [dict(index=i,uuid=nv.nvmlDeviceGetUUID(h),utilization=nv.nvmlDeviceGetUtilizationRates(h).gpu,
               memory=sum(p.usedGpuMemory for p in nv.nvmlDeviceGetComputeRunningProcesses(h))//1048576,contexts=[p.pid for p in nv.nvmlDeviceGetComputeRunningProcesses(h)]) for i,h in enumerate(handles)]
        first=snapshot()
        for g,h in zip(first,handles):
            assert g['uuid']==old['gpus'][g['index']]['uuid']
            assert g['contexts']==[p['pid'] for p in old['gpu_processes'] if p['gpu_uuid']==g['uuid']] and len(g['contexts'])==1
            assert not nv.nvmlDeviceGetGraphicsRunningProcesses(h)
            device='nvidia'+str(nv.nvmlDeviceGetMinorNumber(h))
            w=old['gpu_workers'][device]
            assert m.v3.alive(w) and int(m.proc_fields(w['pid'])[1])==old['supervisor']['pid']
            assert {f.resolve().name for f in (Path('/proc')/str(w['pid'])/'fd').iterdir() if f.resolve().name in old['gpu_workers']}=={device}
            assert g["memory"]==73578 and g['utilization']>0
        print(m.v3.now(),'verified run.py and four assigned contexts, starting incremental transition',flush=True)
        with (j/'service.log').open('xb') as log:
            proc=subprocess.Popen(argv,cwd=s,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        ident=m.v3.identity(proc.pid)
        m.v3.write(j/'supervisor.json',ident,True)
        with (j/'transition.jsonl').open('x') as out:
            for k in range(240):
                rows=snapshot()
                print(json.dumps(dict(at=m.v3.now(),gpus=rows)),file=out,flush=True)
                if k%5==0: print(m.v3.now(),[(a['index'],a['memory'],a['utilization']) for a in rows],flush=True)
                if proc.poll() is not None: raise RuntimeError('controller startup failed')
                if hb.is_file() and read(hb)['pid']==proc.pid and len(read(hb)['gpus'])==4:
                    break
                time.sleep(1)
            else: raise RuntimeError('incomplete handover, inspect live workers')
        assert m.v3.alive(ident) and m.v3.alive(old['supervisor'])
        assert not any(m.v3.alive(w) for w in old['gpu_workers'].values())
        assert all(len(g['contexts'])==1 and g['memory']<1024 and g['utilization']>0 for g in rows)
        reg=dict(pid=proc.pid,uid=os.getuid(),cwd=str(s),argv=argv,executable=argv[0],env=env,
                 script=str(a),script_sha256=sha(a),status_path=str(hb),
                 gpus=[dict(index=x['index'],uuid=x['uuid']) for x in rows],
                 supervisor=ident,created=m.v3.now(),source_manifest_sha256=sha(j/'current.json'),source_manifest=str(j/'current.json'))
        assert m.h3.matching(reg)==[ident] and b.parent_env_ok(reg,ident)
        assert all(int(m.proc_fields(z['worker_pid'])[1])==proc.pid for z in read(hb)['gpus'])
        m.v3.write(m.h3.REGISTRY,reg,True)
        for rep in range(2):
            if rep: time.sleep(6)
            check=m.inspect(b,b.profile(),ident)
            print(m.v3.now(),'inspection',check['ok'],check['problems'],flush=True)
            assert check['ok']
            m.v3.write(j/f'inspection-{rep}.json',b.v3_inspect(reg,ident),True)
        print(m.v3.now(),'verified new controller twice, all four workers active',flush=True)
    (j/'commission.done').write_text('verified\n')
    proc.wait()
    print(m.v3.now(),'holder ended',proc.returncode,flush=True)
if __name__=='__main__':main()
