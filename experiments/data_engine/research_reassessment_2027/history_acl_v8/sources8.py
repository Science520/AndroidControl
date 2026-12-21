from common4 import *
J=W.parent/'history_acl_v7'
def inventory():
    cp={};models={};inits={}
    for f in sorted((J/'private').glob('*-1/launch.json')):
        for name,t in read(f)['tasks'].items():
            if not t['n'] or not t['r']:continue
            s=t['seed'];a=t['c'];d=f.parent/name
            assert read(f.parent/'audit.json')['success']
            assert read(d/'checked.json')['adapter']==digest(d/'3000/adapter_model.safetensors')
            models[s,a]=d/'3000'
            fork=ROOT/t['fork']
            assert cp.setdefault(s,fork)==fork
            init=read(d/'fit.json')['init']
            assert inits.setdefault(s,init)==init
    assert len(cp)==len(inits)==10 and len(models)==30
    return cp,models,inits
def inputs8():
    cp,models,_=inventory()
    files=[W/f for f in ('AUTHORIZATION.md','LOCK8.md','PANEL_Q.md','panel8.py','render8.py','grammar8.py','prepare8.py','tests8.py','analyze8.py','sources8.py','driver.py','wide_flow.py','wide_dispatch.py','wide_route.py','wide_guard.py','start.sh','offline5.sh','worker4.py','common4.py','schedule.sh','allocation5.py','telemetry.py','witness.py','score4.py','parse.py','independent8.py','dose.csv','remote_review.sh')]
    files.extend([MAN,V/'v3.py',ARCH/'design.py',B4/'train.index',B4/'dev.index',J/'private/training',J/'continuation.json',J/'capability.csv',J/'counts.csv',V.parent/'history_format_v2/private/C.gold',V.parent/'history_format_v2/private/C.cases'])
    files.extend(Q/k for k in ('B','BL','C','R.gold','R.cases','R.index','R.groups'))
    for s,p in cp.items():
        files.extend(p/k for k in ('manifest.json','adapter_model.safetensors','state.pt'))
        files.extend([Q/f'{s}.plans',Q/f'{s}.train',J/f'private/{s}.plans'])
    for p in models.values():files.extend(p/k for k in ('adapter_model.safetensors','adapter_config.json'))
    return {os.path.relpath(f,W):digest(f) for f in files}
