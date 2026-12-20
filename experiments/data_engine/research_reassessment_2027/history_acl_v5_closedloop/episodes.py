"""Offline AndroidWorld development pilot. The setup/reset UI never enters model history."""
import os,json,sys,subprocess,select,time,traceback
from pathlib import Path
import numpy as np
import device as d
from actions import command
from verify_resets import verify
aw=d.aw
HERE=d.HERE
P=HERE/'private'
seed=int(sys.argv[1]) if __name__=='__main__' else 5101
run=P/('live-'+str(seed))
d.RESULT=run
log=d.record

def write(path,value):
    tmp=path.with_suffix('.part')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n')
    tmp.replace(path)

def ask(proc,case):
    proc.stdin.write(json.dumps(case)+'\n')
    proc.stdin.flush()
    if not select.select([proc.stdout],[],[],360)[0]:
        raise TimeoutError('policy timeout')
    line=proc.stdout.readline()
    if not line:raise RuntimeError('policy terminated')
    return json.loads(line)

def rows(t,env,pkg):
    data=aw.contacts_utils.list_contacts(env.controller) if pkg==d.CONTACT else t.list_rows(env)
    return d.sha(str(sorted(map(str,data))).encode())

def start(env,t,app,pkg):
    d.safe()
    aw.adb_utils.press_home_button(env.controller)
    aw.adb_utils.close_app(app,env.controller)
    if pkg==d.CONTACT:
        aw.contacts_utils.clear_contacts(env.controller)
    aw.app_snapshot.restore_snapshot(app,env.controller)
    d.shell('date 1015153423.00')
    d.launch(env,app,pkg)
    time.sleep(12)
    _,root=d.confirm(pkg)
    im=aw.shot()
    time.sleep(4)
    assert np.array_equal(im,aw.shot()) and d.focus(pkg)
    assert float(t.is_successful(env))==0.
    xml=aw.et.tostring(root,encoding='utf-8')
    return im,xml,dict(screen=d.sha(im.tobytes()),xml=d.sha(xml),db=rows(t,env,pkg))

def episode(proc,env,t,app,pkg,arm,cell,initial,folder):
    state=initial
    hist=[]
    for i in range(12):
        if (P/'STOP').exists():raise InterruptedError('STOP')
        d.safe()
        if not d.focus(pkg):return 'outside_app',0
        f=folder/f'{i}.npy'
        np.save(f,state)
        req=dict(arm=arm,cell=cell,frame=str(f),goal=t.goal,history=hist[-3:])
        write(folder/f'{i}.request.json',req)
        log('infer',episode=folder.name,step=i,history=len(req['history']))
        out=ask(proc,req)
        write(folder/f'{i}.output.json',out)
        if out['error']!='valid':return 'invalid_'+out['error'],0
        a=out['action']
        cmd=command(a,pkg)
        if cmd is None:return 'blocked_action',0
        d.safe()
        if not d.focus(pkg):return 'outside_app',0
        if cmd==['reopen']:
            env.execute_action(aw.json_action.JSONAction(action_type='open_app',app_name=app))
        elif cmd:
            reply=d.adb('shell',*cmd).decode()
            if 'Error' in reply or 'Exception' in reply:raise RuntimeError('input injection failed')
        hist.append(a)
        time.sleep(5)
        reward=float(t.is_successful(env))
        assert reward in (0.,1.)
        after=aw.shot()
        np.save(folder/'last.npy',after)
        log('acted',episode=folder.name,step=i,action=a['action'],reward=reward,
            before=d.sha(state.tobytes()),after=d.sha(after.tobytes()))
        if reward:return 'success',1
        if len(hist)>=3 and hist[-1]==hist[-2]==hist[-3]:return 'repeated_action',0
        state=after
    return 'step_limit',0

def main():
    assert __debug__ and seed in (5101,5102)
    run.mkdir(mode=0o700)
    if seed in (5101,5102):
        preflight=verify(P/json.loads((HERE/'reset_summary.json').read_text())['run'])
        assert len(preflight['results'])==3
    d.safe()
    assert d.shell('settings get global wifi_on')=='0'
    env=d.Live()
    gpu=os.environ.get('AW_GPU','')
    assert bool(gpu)==(seed==5102)
    log('begin',seed=seed,device='gpu3' if gpu else 'cpu')
    child=dict(os.environ,CUDA_VISIBLE_DEVICES=gpu)
    child.pop('LD_LIBRARY_PATH',None)
    results=[]
    with subprocess.Popen(['bash','model.sh',str(seed)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
            text=True,env=child) as proc:
        try:
            for j,t in enumerate(aw.tasks()):
                if j not in (0,2):continue
                app=t.app_names[0]
                pkg=(d.CONTACT if j==0 else d.EXPENSE)
                assert aw.adb_utils.extract_package_name(aw.adb_utils.get_adb_activity(app))==pkg
                d.setup_app(env,app,pkg)
                t.initialize_task(env)
                try:
                    assert float(t.is_successful(env))==0
                    aw.adb_utils.close_app(app,env.controller)
                    aw.app_snapshot.save_snapshot(app,env.controller)
                    baseline=None
                    for k,arm in enumerate(('fixed','all_four')):
                        cells=['Haab','Hkab','Taab','Tkab']
                        if k:cells.reverse()
                        for cell in cells:
                            folder=run/(t.name+'-'+arm+'-'+cell)
                            folder.mkdir()
                            log('reset',episode=folder.name)
                            item=dict(task=t.name,arm=arm,cell=cell,seed=seed)
                            try:
                                im,xml,signature=start(env,t,app,pkg)
                                write(folder/'start.json',signature)
                                (folder/'start.xml').write_bytes(xml)
                                np.save(folder/'start.npy',im)
                                if baseline is None:baseline=signature
                                if signature!=baseline:
                                    raise ValueError('reset mismatch')
                                reason,reward=episode(proc,env,t,app,pkg,arm,cell,im,folder)
                                item.update(reason=reason,reward=reward)
                            except (InterruptedError,TimeoutError):
                                raise
                            except Exception as e:
                                traceback.print_exc()
                                item.update(reason='infra_'+type(e).__name__,reward=None)
                                if proc.poll() is not None:raise
                            finally:
                                aw.adb_utils.close_app(app,env.controller)
                            results.append(item)
                            log('result',**item)
                            write(run/'episodes.json',results)
                finally:
                    t.tear_down(env)
                    if pkg==d.CONTACT:aw.contacts_utils.clear_contacts(env.controller)
        finally:
            proc.stdin.close()
            try:proc.wait(timeout=20)
            except subprocess.TimeoutExpired:proc.kill()
    assert len(results)==16
    valid=[x for x in results if x['reward'] is not None]
    summary=dict(seed=seed,planned=16,scored=len(valid),successes=sum(x['reward'] for x in valid),
        infra_failed=len(results)-len(valid),decodes=len(list(run.glob('*/*.output.json'))))
    log('summary',**summary)
    write(run/'summary.json',summary)
    if len(valid)!=16:raise SystemExit(2)

if __name__=='__main__':main()
