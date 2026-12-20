"""Prepare disjoint emulator homes for the two preassigned 5102 templates. CPU only."""
from pathlib import Path
import json,hashlib,os,socket,subprocess as sp,sys,time,shlex
A=Path(__file__).resolve().parent
P=A/'private'
V=A.parent/'history_acl_v5'
ROOT=A.parents[3]
out=P/'dual5102'
devices={2:(15077,5584,'ContactsAddContact',0),3:(15087,5586,'ExpenseAddSingle',2)}
def lane(i):return out/f'gpu{i}'
def session(i):return 'ac-aw5102-clone'+str(i)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def materialize(i):
    port,serial,task,index=devices[i]
    work=lane(i)
    (work/'private').mkdir(parents=True,mode=0o700)
    for p in (serial,serial+1,port):
        with socket.socket() as s:s.bind(('127.0.0.1',p))
    sources={}
    for name in ['recovery_boot.sh','recovery_check.sh','live.sh','model.sh','stop.sh','recovery_device.py','device.py','screen.py','episodes.py','actions.py','policy.py','verify_resets.py']:
        data=(A/name).read_text()
        if name in ['recovery_boot.sh','recovery_check.sh','stop.sh','live.sh','device.py','recovery_device.py']:
            data=data.replace('15067',str(port)).replace('5576',str(serial)).replace('5577',str(serial+1))
            data=data.replace('../history_acl_v5/private',str(V/'private'))
        if name=='model.sh':
            data=data.replace('root=$(realpath ../../../..)','root='+shlex.quote(str(ROOT))).replace('$PWD/../history_acl_v5',str(V))
        if name=='episodes.py':
            data=data.replace('if j not in (0,2):continue',f'if j!={index}:continue\n                assert t.name=={task!r}')
            data=data.replace("'gpu3' if gpu",f"'gpu{i}' if gpu")
            data=data.replace('len(results)==16','len(results)==8').replace('planned=16','planned=8').replace('len(valid)!=16','len(valid)!=8')
            assert 'planned=8' in data and 'if j not in' not in data
        path=work/name
        path.write_text(data)
        sources[name]=[digest(A/name),digest(path)]
        if name.endswith('.py'):compile(data,name,'exec')
        else:sp.run(['bash','-n',path],check=True)
    (work/'manifest.json').write_text(json.dumps(dict(seed=5102,gpu=i,port=port,emulator=serial,template=task,sources=sources),indent=2))
def preflight(i):
    from verify_resets import verify
    d=lane(i)
    cmd='umask 077; export PATH='+shlex.quote(os.environ['PATH'])+'; nice -n 10 bash recovery_boot.sh >private/boot.log 2>&1'
    sp.run(['tmux','new-session','-d','-s',session(i),'-c',str(d),cmd],check=True)
    for _ in range(150):
        if (d/'private/current').is_file():break
        if sp.run(['tmux','has-session','-t','='+session(i)],stderr=sp.DEVNULL).returncode:raise RuntimeError('boot failed')
        time.sleep(2)
    else:raise TimeoutError('clone startup')
    time.sleep(10)
    path=d/'private/check.log'
    with path.open('x') as f:
        sp.run(['bash','recovery_check.sh'],cwd=d,stdout=f,stderr=sp.STDOUT,timeout=4800,check=True)
    start,=[json.loads(l) for l in path.read_text().splitlines() if l.startswith('{"utc":') and '"stage": "start"' in l]
    report=verify(d/'private'/start['directory'])
    assert len(report['results'])==3
    (d/'reset_summary.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':
    assert __debug__ and not os.getenv('AW_GPU')
    if len(sys.argv)==1:
        assert not (P/'live-5102').exists() and not (P/'STOP').exists()
        assert json.loads((P/'status.json').read_text())['phase']=='waiting for clean managed GPU handoff'
        out.mkdir(mode=0o700)
        for i in devices:materialize(i)
        for i in devices:
            cmd='umask 077; export PATH='+shlex.quote(os.environ['PATH'])+'; '+shlex.quote(sys.executable)+' -Bu dual_preflight.py '+str(i)+' >private/dual5102/gpu'+str(i)+'/preflight.log 2>&1; echo $? >private/dual5102/gpu'+str(i)+'/preflight.exit'
            sp.run(['tmux','new-session','-d','-s',f'ac-aw5102-pre{i}','-c',str(A),cmd],check=True)
    else:preflight(int(sys.argv[1]))
