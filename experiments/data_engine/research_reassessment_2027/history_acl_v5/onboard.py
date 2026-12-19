"""Isolated AVD only. Onboarding UI actions preceding initialization are shared across policies."""
from awcheck import *
def inspect_ui():
    _,root=tree()
    elements=[e for e in root.iter('node')]
    print(now(),'screen',[(e.get('package'),e.get('text','')[:24],e.get('content-desc','')[:20]) for e in elements if e.get('text') or e.get('content-desc')][:12])
    return elements
def press(el):
    x,y,x2,y2=map(int,re.findall(r'-?\d+',el.get('bounds')))
    env.execute_action(json_action.JSONAction(action_type='click',x=(x+x2)//2,y=(y+y2)//2))
def handle(app):
    activity=adb_utils.get_adb_activity(app)
    print(now(),shell('am start -W -n '+activity))
    time.sleep(12)
    for _ in range(8):
        try:els=inspect_ui()
        except Exception as ex:print(now(),type(ex));time.sleep(14);continue
        shown={e.get('package') for e in els}
        choices={'got it',"don't allow",'skip','next','continue','wait','not now'}
        opts=[el for el in els if el.get('text','').lower().replace('’',"'") in choices and el.get('package') in ('com.android.systemui','com.android.permissioncontroller','com.google.android.permissioncontroller','android',activity.split('/')[0])]
        if not opts:
            if activity.split('/')[0] in shown:
                print(now(),'CHECK',app)
                return
            raise RuntimeError('Unexpected package set')
        print(now(),'select',opts[0].get('text'))
        press(opts[0]);time.sleep(9)
    print(now(),'failed to confirm',app)
if __name__=='__main__':
    env=Live()
    for app in sys.argv[1:]:
        try:handle(app)
        except Exception:traceback.print_exc()
