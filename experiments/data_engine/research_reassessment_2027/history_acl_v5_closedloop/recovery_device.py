"""AndroidWorld isolated reset regression. Never use production device or ADB ports."""
import hashlib, json, os, re, subprocess, time, sys, traceback
from pathlib import Path
import numpy as np
import awcheck as aw

HERE=Path(__file__).resolve().parent
D=Path(os.environ["ANDROID_AVD_HOME"]).parent
PORT, SERIAL="15067","emulator-5576"
SDK=aw.P/"sdk"
from screen import CONTACT, EXPENSE, home_ready
RESULT=HERE/"private"/(time.strftime("check-%Y%m%d-%H%M%S",time.gmtime()))
if not __debug__ or not D.name.startswith("ac5-isolated.") or D.parent!=Path("/tmp"):
    raise RuntimeError("Only disposable emulator clone allowed")


def check_clone():
    lock=D/"avd/AndroidWorldAvd.avd/hardware-qemu.ini.lock"
    pid=int(lock.read_bytes().rstrip(b"\0\n"))
    cmd=Path("/proc",str(pid),"cmdline").read_bytes().split(b"\0")
    assert b"qemu" in cmd[0] and b"5576" in cmd and Path("/proc",str(pid),"cwd").resolve()==D


def adb(*args):
    check_clone()
    return subprocess.check_output([SDK/"platform-tools/adb","-P",PORT,"-s",SERIAL,*args],timeout=180)


def shell(cmd):
    return adb("shell",cmd).decode().strip()


def safe():
    assert adb("emu","avd","name").decode().split()==["AndroidWorldAvd","OK"]
    assert shell("getprop sys.boot_completed; getprop ro.kernel.qemu; getprop ro.build.version.sdk; settings get global airplane_mode_on; id -u").split()==["1","1","33","1","0"]


class Controller(aw.Controller):
    def __init__(self):
        safe()
        cfg=aw.config_classes.AdbControllerConfig(adb_path=str(SDK/"platform-tools/adb"),
                adb_server_port=int(PORT), device_name=SERIAL,default_timeout=180)
        self.adb=aw.adb_controller.AdbController(cfg)
        self.parser=aw.adb_call_parser.AdbCallParser(self.adb)
        self.env=self

    def execute_adb_call(self,req):
        check_clone()
        return super().execute_adb_call(req)


# Redirect just the I/O of the pinned v5 harness inside this process.
aw.adb=adb
aw.safe=safe
aw.Controller=Controller


def record(stage, **kw):
    entry=dict(utc=aw.now(),stage=stage,**kw)
    print(json.dumps(entry),flush=True)
    with (RESULT/"events.jsonl").open("a") as fp:
        print(json.dumps(entry),file=fp)


def ready():
    for k in range(110):
        try:
            if shell("getprop sys.boot_completed")=="1":
                break
        except (subprocess.SubprocessError, OSError):
            pass
        if k%6==0:
            record("waiting for boot",poll=k)
        time.sleep(10)
    else:
        raise TimeoutError("boot not completed")
    check_clone()
    assert adb("emu","avd","name").decode().split()==["AndroidWorldAvd","OK"]
    assert shell("getprop ro.kernel.qemu;getprop ro.build.version.sdk").split()==["1","33"]
    if shell("id -u")!="0":
        adb("root")
        time.sleep(8)
        adb("wait-for-device")
    assert shell("id -u")=="0"
    shell("svc wifi disable; settings put global airplane_mode_on 1; "
          "cmd notification set_dnd none; settings put global power_sounds_enabled 0; "
          "settings put secure charging_sounds_enabled 0; settings put system notification_sound null; "
          "settings put system sound_effects_enabled 0; settings put system haptic_feedback_enabled 0")
    # Unrelated background sync/indexing competes with the CPU-only emulator.
    if shell("getprop ro.hardware")=="ranchu" and shell("cat /sys/devices/system/cpu/online")=="0-3":
        # Two virtual CPUs on a single TCG thread. Only inside the checked guest.
        shell("for i in 3 2; do echo 0 > /sys/devices/system/cpu/cpu$i/online; done")
        record("guest CPU list",online=shell("cat /sys/devices/system/cpu/online"))
    for bg in ("com.google.android.googlequicksearchbox","com.google.android.calendar",
               "com.google.android.apps.photos","com.google.android.as","com.google.android.as.oss"):
        if bg not in shell("pm list packages -d"):
            record("setup disabled background package",result=shell("pm disable-user --user 0 "+bg))
    safe()
    shell("settings put global auto_time 0; settings put global auto_time_zone 0; "
          "settings put global window_animation_scale 0; settings put global transition_animation_scale 0; "
          "settings put global animator_duration_scale 0; settings put system screen_off_timeout 2147483647; "
          "input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard")
    # Only on a verified disposable emulator, before any app baseline is taken.
    # Leave the unresponsive Pixel launcher via a built-in local system activity.
    safe()
    record("launcher recovery",detail=shell("am start -a android.settings.SETTINGS"))
    time.sleep(15)
    # sys.boot_completed alone can be stale during a framework restart on TCG.
    for i in range(90):
        current=shell("dumpsys window displays | grep mCurrentFocus || true").splitlines()
        load=float(shell("cat /proc/loadavg").split()[0])
        if (current and "Window{" in current[-1] and "FallbackHome" not in current[-1]
                and "Not Responding" not in current[-1] and load<6):
            break
        if i%3==0:
            record("waiting for settled foreground",load=load,window=current[-1:] or None)
        if current and "Not Responding" in current[-1] and load<12:
            try:
                _,surface=aw.tree()
                launcher="Not Responding: com.google.android.apps.nexuslauncher}" in current[-1]
                restart=(launcher or ("Not Responding: com.android.systemui}" in current[-1] and i>=3))
                text,button=("Close app","aerr_close") if restart else ("Wait","aerr_wait")
                for e in surface.iter("node"):
                    if (e.get("package")=="android" and e.get("text")==text
                            and e.get("resource-id")=="android:id/"+button
                            and e.get("enabled")=="true"):
                        if shell("dumpsys window displays | grep mCurrentFocus | tail -1")==current[-1].strip():
                            x,y,x1,y1=map(int,re.findall(r"-?\d+",e.get("bounds")))
                            shell(f"input tap {(x+x1)//2} {(y+y1)//2}")
                            record("warmup ANR",button=text)
                            if launcher:
                                shell("am start -a android.settings.SETTINGS")
                        break
            except (RuntimeError,subprocess.SubprocessError,aw.et.ParseError):
                record("warmup tree unavailable")
        time.sleep(15)
    else:
        raise TimeoutError("Android framework not settled")
    if shell("date +%Y%m%d")!="20231015":
        shell("date 1015153423.00")
    # Suppress notification permission prompts by marking the denied grant as user-set.
    shell("pm revoke "+CONTACT+" android.permission.POST_NOTIFICATIONS; "
          "pm set-permission-flags "+CONTACT+" android.permission.POST_NOTIFICATIONS user-set user-fixed")
    # Freeze system chrome on the clone. Never crop, mask or edit the captured pixels.
    shell("settings put global sysui_demo_allowed 0; "
          "settings put secure immersive_mode_confirmations confirmed; "
          "cmd statusbar send-disable-flag clock notification-icons system-icons notification-peek")
    record("clone ready",size=shell("wm size"),locale=shell("getprop ro.product.locale"),
           chrome="system clock and icons off")


def focus(pkg):
    lines=shell("dumpsys window displays | grep mCurrentFocus").splitlines()
    return bool(lines) and all((" "+pkg+"/") in s for s in lines)


def tree():
    for k in range(4):
        try:
            return aw.tree()
        except (RuntimeError,subprocess.SubprocessError,aw.et.ParseError) as e:
            record("retry_tree",attempt=k,error=type(e).__name__)
            time.sleep(5)
    raise RuntimeError("No fresh hierarchy")


def confirm(pkg,setup=False):
    for k in range(10):
        f,root=tree()
        nodes=list(root.iter("node"))
        packages={e.get("package") for e in nodes}
        top=focus(pkg)
        if setup:
            # Only dismiss known first-run surfaces. Never interact after snapshot.
            clicked=False
            for e in nodes:
                owner=e.get("package")
                txt=e.get("text","").lower().replace("’","'")
                if ((owner==CONTACT and txt in {"skip","got it","not now"})
                    or (owner=="android" and txt=="wait")
                    or (owner=="com.android.systemui" and txt=="got it")
                    or (owner in {"com.google.android.permissioncontroller","com.android.permissioncontroller"}
                        and txt=="don't allow")):
                    x,y,x1,y1=map(int,re.findall(r"-?\d+",e.get("bounds")))
                    shell(f"input tap {(x+x1)//2} {(y+y1)//2}")
                    record("setup dismissed",package=owner,button=txt)
                    clicked=True
                    break
            if clicked:
                time.sleep(5)
                continue
        if top and pkg in packages:
            if home_ready(pkg,root):
                return f,root
            record("waiting for loaded home",attempt=k,package=pkg)
        record("waiting for expected app",attempt=k,focus=top,packages=sorted(packages))
        time.sleep(5)
    raise RuntimeError("expected app is not ready")


class Live(aw.Live):
    def execute_action(self,action):
        if action.action_type!="open_app":
            return super().execute_action(action)
        safe()
        # VIEW content://contacts/people/ resolves to Messaging on this API 33 image.
        # Resolve only the pinned AndroidWorld activity and check its package.
        if action.app_name not in ("contacts","pro expense"):
            raise ValueError("Outside isolated test apps")
        component=aw.adb_utils.get_adb_activity(action.app_name)
        assert component.split("/")[0] in (CONTACT,EXPENSE)
        response=shell("am start -n "+component)
        if "Error" in response or "Exception" in response:
            raise RuntimeError("failed to start component")


def launch(env,app,pkg,setup=False):
    env.execute_action(aw.json_action.JSONAction(action_type="open_app",app_name=app))
    time.sleep(10)
    return confirm(pkg,setup)


def setup_app(env,app,pkg):
    aw.adb_utils.close_app(app,env.controller)
    launch(env,app,pkg,True)
    if pkg==CONTACT:
        # Neutral blank area on the verified empty contact list closes the help tooltip.
        shell("input tap 550 1180")
        time.sleep(5)
        confirm(pkg,True)
    aw.adb_utils.press_home_button(env.controller)
    aw.adb_utils.close_app(app,env.controller)
    aw.app_snapshot.save_snapshot(app,env.controller)
    record("saved baseline",package=pkg)


def sha(x):
    return hashlib.sha256(x).hexdigest()


def run(env,t):
    app=t.app_names[0]
    pkg=aw.adb_utils.extract_package_name(aw.adb_utils.get_adb_activity(app))
    assert pkg in (CONTACT,EXPENSE)
    record("begin",task=t.name)
    setup_app(env,app,pkg)
    t.initialize_task(env)
    try:
        r=float(t.is_successful(env))
        assert r==0
        record("initial",task=t.name,reward=r)
        # Capture an initialized checkpoint. Each branch restores the same app data.
        aw.adb_utils.close_app(app,env.controller)
        aw.app_snapshot.save_snapshot(app,env.controller)
        seen=[]
        for i in range(2):
            aw.adb_utils.press_home_button(env.controller)
            aw.app_snapshot.restore_snapshot(app,env.controller)
            shell("date 1015153423.00")
            launch(env,app,pkg)
            # The Contacts account avatar may be drawn after the bottom navigation.
            time.sleep(12)
            f,root=confirm(pkg)
            ui=aw.representation_utils.forest_to_ui_elements(f)
            assert any(u.package_name==pkg for u in ui)
            xml=RESULT/f"{t.name}{i}.xml"
            aw.et.ElementTree(root).write(xml,encoding="utf-8")
            first=aw.shot()
            assert focus(pkg)
            time.sleep(4)
            im=aw.shot()
            assert focus(pkg)
            np.save(RESULT/f"{t.name}{i}.first.npy",first)
            if not np.array_equal(first,im):
                np.save(RESULT/f"{t.name}{i}.unstable.npy",im)
                raise RuntimeError("App still changing after loaded home")
            np.save(RESULT/f"{t.name}{i}.npy",im)
            db=aw.contacts_utils.list_contacts(env.controller) if pkg==CONTACT else t.list_rows(env)
            trace=sha(str([(x.resource_name,x.bbox_pixels,x.text) for x in ui]).encode())
            info=dict(screen=sha(im.tobytes()),tree=trace,db=sha(str(sorted(map(str,db))).encode()),focus=True)
            seen.append((info,im))
            record("check",task=t.name,attempt=i,xml=sha(xml.read_bytes()),**info)
            aw.adb_utils.close_app(app,env.controller)
        diff=(seen[0][1]!=seen[1][1]).any(2)
        y,x=np.where(diff)
        ok=seen[0][0]==seen[1][0] and not diff.any()
        record("paired",task=t.name,ok=bool(ok),changed=int(diff.sum()),
               y_range=[int(y.min()),int(y.max())] if diff.any() else [])
        return ok
    finally:
        t.tear_down(env)


def main():
    RESULT.mkdir(mode=0o700)
    record("start",directory=RESULT.name)
    ready()
    env=Live()
    passed=[]
    for t in aw.tasks():
        if len(sys.argv)>1 and t.name not in sys.argv[1:]:
            continue
        try:
            passed.append(run(env,t))
        except Exception as e:
            traceback.print_exc()
            record("failure",task=t.name,error=type(e).__name__)
            passed.append(False)
    record("summary",tested=len(passed),passed=int(sum(passed)))
    if not passed or not all(passed):
        raise SystemExit(1)


if __name__=="__main__":
    main()
