"""Offline isolated AVD transport. Use official AdbCallParser and task validators.
UIAutomator XML substitutes for the A11y forwarder. No simulator gRPC or external services.
"""
from pathlib import Path
import contextlib,os,sys,subprocess,time,random,re,hashlib,json,io,xml.etree.ElementTree as et,traceback
from types import SimpleNamespace as NS
P=Path(__file__).resolve().parent/'private'
repo,=(P/'net').glob('android_world-*')
sys.path.insert(0,str(repo))
from android_env.components import adb_controller,config_classes,adb_call_parser
from android_world.env import adb_utils,actuation,json_action,representation_utils
from android_world.env.android_world_controller import AndroidWorldController
from android_world.utils import contacts_utils,app_snapshot,datetime_utils
from android_world.task_evals.single import contacts,expense
from PIL import Image
import numpy as np
def adb(*args):
    return subprocess.check_output([P/'sdk/platform-tools/adb','-P','15037','-s','emulator-5580',*args],timeout=150)
def shell(cmd):return adb('shell',cmd).decode().strip()
def safe():
    assert not (P/'boot3.exit').exists()
    assert 'AndroidWorldAvd' in adb('emu','avd','name').decode()
    assert shell('getprop sys.boot_completed; getprop ro.kernel.qemu; getprop ro.build.version.sdk; settings get global airplane_mode_on').split()==['1','1','33','1']
class Controller:
    pull_file=AndroidWorldController.pull_file
    push_file=AndroidWorldController.push_file
    def __init__(self):
        safe()
        cfg=config_classes.AdbControllerConfig(adb_path=str(P/'sdk/platform-tools/adb'),adb_server_port=15037,device_name='emulator-5580',default_timeout=150)
        self.adb=adb_controller.AdbController(cfg)
        self.parser=adb_call_parser.AdbCallParser(self.adb)
        self.env=self
    def execute_adb_call(self,req):
        if req.timeout_sec and req.timeout_sec<60:req.timeout_sec=60
        return self.parser.parse(req)
def tree():
    target='/sdcard/awstate'+str(time.time_ns())+'.xml'
    report=shell('uiautomator dump '+target)
    if target not in report:raise RuntimeError('no fresh UI tree')
    data=adb('exec-out','cat',target)
    root=et.fromstring(data)
    nodes=[]
    for j,item in enumerate(root.iter('node')):
        d=item.attrib
        x,y,x1,y1=map(int,re.findall(r'-?\d+',d['bounds']))
        opt={('is_'+k.replace('-','_')):d.get(k)=='true' for k in ['enabled','checked','checkable','focusable','focused','selected','clickable','long-clickable','scrollable']}
        nodes.append(NS(text=d.get('text'),class_name=d.get('class'),view_id_resource_name=d.get('resource-id'),package_name=d.get('package'),content_description=d.get('content-desc'),hint_text=d.get('hint'),is_visible_to_user=True,is_editable=d['class'].endswith('EditText'),bounds_in_screen=NS(left=x,right=x1,top=y,bottom=y1),child_ids=list(range(len(item))),**opt))
    return NS(windows=[NS(tree=NS(nodes=nodes))]),root
class Live:
    def __init__(self):self.controller=Controller()
    def get_state(self,**kw):
        f,_=tree()
        return NS(forest=f,ui_elements=representation_utils.forest_to_ui_elements(f),pixels=shot())
    def execute_action(self,a):
        safe()
        actuation.execute_adb_action(a,[],(1080,2400),self.controller)
def shot():
    a=np.asarray(Image.open(io.BytesIO(adb('exec-out','screencap','-p'))).convert('RGB'))
    assert a.shape==(2400,1080,3)
    return a
def tasks(n=0):
    random.seed(5151+n);np.random.seed(5151+n)
    return [contacts.ContactsAddContact(dict(name='Ava Example',number='2025550112')),contacts.ContactsNewContactDraft(dict(first='Ava',last='Example',phone='202-555-0112',phone_label='Home')),expense.ExpenseAddSingle(expense.ExpenseAddSingle.generate_random_params())]
def nodes():
    f,r=tree()
    return [(z.get('resource-id','').split('/')[-1],z.get('text'),z.get('content-desc'),z.get('bounds')) for z in r.iter('node') if z.get('clickable')=='true' or z.get('text') or z.get('content-desc')]
def now():return time.strftime('%FT%TZ',time.gmtime())
if __name__=='__main__':
    if sys.argv[1]=='dry':
        print([t.name for t in tasks()]);sys.exit()
    env=Live()
    print(now(),shell('wm size;getprop ro.product.locale'))
    if sys.argv[1]=='apps':
        for k in ['contacts','pro expense']:
            print(now(),'launch',k)
            adb_utils.launch_app(k,env.controller)
            time.sleep(18)
            print(now(),nodes()[:23])
            adb_utils.close_app(k,env.controller)
    elif sys.argv[1]=='test':
        for t in tasks():
            try:
                print(now(),t.name,'initializing')
                t.initialize_task(env)
                print(now(),t.name,'initial reward',t.is_successful(env))
                t.tear_down(env)
            except Exception:traceback.print_exc()
