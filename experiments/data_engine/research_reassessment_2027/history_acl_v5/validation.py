"""Final device preflight after onboarding. Capture two blind resets for each template."""
from awcheck import *
env=Live()
def record(**kw):
    print(now(),kw,flush=True)
    with (P/'avdvalid.jsonl').open('a') as fp:fp.write(json.dumps(dict(utc=now(),**kw))+'\n')
def fresh():
    for i in range(3):
        try:return tree()
        except Exception as e:
            record(stage='dump failure',reason=type(e).__name__)
            time.sleep(7)
    raise RuntimeError('no live tree')
def state(**kw):
    f,_=fresh()
    return NS(forest=f,ui_elements=representation_utils.forest_to_ui_elements(f),pixels=shot())
env.get_state=state
for t in tasks():
    app=t.app_names[0]
    try:
        record(task=t.name,stage='begin')
        adb_utils.press_home_button(env.controller)
        adb_utils.close_app(app,env.controller)
        app_snapshot.save_snapshot(app,env.controller)
        t.initialize_task(env)
        r=float(t.is_successful(env))
        record(task=t.name,stage='initial',reward=r)
        assert r==0.
        seen=[]
        for a in range(2):
            adb_utils.press_home_button(env.controller)
            time.sleep(8)
            env.execute_action(json_action.JSONAction(action_type='open_app',app_name=app))
            time.sleep(20)
            f,_=fresh()
            ui=representation_utils.forest_to_ui_elements(f)
            top=shell('dumpsys window |grep mCurrentFocus')
            pkg=adb_utils.extract_package_name(adb_utils.get_adb_activity(app))
            focus=any(pkg in u for u in top.splitlines()) and any(v.package_name==pkg for v in ui)
            shell('date 1015153423.00')
            time.sleep(4)
            im=shot()
            np.save(P/(t.name+str(a)+'.npy'),im)
            screen=hashlib.sha256(im.tobytes()).hexdigest()
            sig=hashlib.sha256(str([(x.resource_name,x.bbox_pixels,x.text) for x in ui]).encode()).hexdigest()
            db=contacts_utils.list_contacts(env.controller) if app=='contacts' else t.list_rows(env)
            key=hashlib.sha256(str(sorted(map(str,db))).encode()).hexdigest()
            seen.append([screen,sig,key,focus])
            record(task=t.name,stage='check',attempt=a,screen=screen,tree=sig,db=key,focus=focus)
            adb_utils.close_app(app,env.controller)
        aa,bb=[np.load(P/(t.name+str(i)+'.npy')) for i in (0,1)]
        changed=np.any(aa!=bb,axis=2)
        record(task=t.name,stage='paired',ok=seen[0]==seen[1] and seen[0][-1],changed=int(changed.sum()))
    except Exception as e:
        traceback.print_exc()
        record(task=t.name,stage='failure',error=type(e).__name__)
    finally:
        if t.initialized:
            try:t.tear_down(env)
            except Exception as e:record(task=t.name,stage='teardown',error=type(e).__name__)
