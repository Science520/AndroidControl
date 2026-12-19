from awcheck import *
env=Live()
def report(**kw):
    print(now(),kw,flush=True)
    with (P/'awtech.jsonl').open('a') as fp:fp.write(json.dumps(dict(utc=now(),**kw))+'\n')
for t in tasks():
    try:
        report(task=t.name,stage='begin')
        t.initialize_task(env)
        report(task=t.name,stage='initialized',clock=shell('date -u'))
        reward=float(t.is_successful(env))
        report(task=t.name,stage='initial',reward=reward)
        assert reward==0
        stable=[]
        for attempt in range(2):
            adb_utils.press_home_button(env.controller)
            time.sleep(14)
            env.execute_action(json_action.JSONAction(action_type='open_app',app_name=t.app_names[0]))
            time.sleep(25)
            state=env.get_state()
            top=shell('dumpsys window |grep -m 1 mCurrentFocus')
            packages=sorted(set(u.package_name for u in state.ui_elements if u.package_name))
            h=hashlib.sha256(state.pixels.tobytes()).hexdigest()
            pkg=adb_utils.extract_package_name(adb_utils.get_adb_activity(t.app_names[0]))
            signature=hashlib.sha256(str([(a.text,a.resource_name,a.bbox_pixels) for a in state.ui_elements]).encode()).hexdigest()
            ok=pkg in top and pkg in packages and not any(x in top for x in ['Not Responding','Error'])
            report(task=t.name,stage='reset',attempt=attempt,screen=h,tree=signature,focus=ok,packages=packages)
            stable.append((h,signature,ok))
            adb_utils.close_app(t.app_names[0],env.controller)
        report(task=t.name,stage='paired',ok=stable[0]==stable[1] and stable[0][-1])
    except Exception as e:
        traceback.print_exc()
        report(task=t.name,stage='failure',error=type(e).__name__)
    finally:
        if t.initialized:
            try:t.tear_down(env)
            except Exception as e:report(task=t.name,stage='teardown',error=type(e).__name__)
