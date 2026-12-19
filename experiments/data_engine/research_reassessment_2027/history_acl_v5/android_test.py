"""No device I/O. Validate strict schema then instantiate upstream actions."""
from common4 import *
from score4 import score
import importlib.util,unittest,math,ast
repo,=(Q/'net').glob('android_world-*')
aw=repo/'android_world'
spec=importlib.util.spec_from_file_location('awjson',aw/'env/json_action.py')
awjson=importlib.util.module_from_spec(spec);spec.loader.exec_module(awjson)
def convert(text,o='a',width=1080,height=2400):
    assert width>1 and height>1
    if score(text,o,{'action':'back'})['I']:raise ValueError('invalid or incomplete action')
    a=json.loads(text);k=a.pop(KEYS[o])
    if k in ('click','long_press'):
        a.update(x=round(a['x']*(width-1)),y=round(a['y']*(height-1)))
    if k=='open_app' and a['app_name'].lower() not in {'contacts','pro expense'}:raise ValueError('unsupported app')
    if k=='type' and not a['text']:raise ValueError('empty')
    return awjson.JSONAction(action_type={'type':'input_text','home':'navigate_home','back':'navigate_back'}.get(k,k),**a)
class Tests(unittest.TestCase):
    def test_actions(self):
        self.assertEqual(convert('{"kind":"click","x":1,"y":0}','k').as_dict(),dict(action_type='click',x=1079,y=0))
        self.assertEqual(convert('{"action":"long_press","x":0.5,"y":0.5}').y,1200)
        self.assertEqual(convert('{"action":"type","text":"Sample"}').action_type,'input_text')
        for d in ['left','right','up','down']:
            self.assertEqual(convert(dump(dict(action='scroll',direction=d))).direction,d)
        for k,v in [('wait','wait'),('back','navigate_back'),('home','navigate_home')]:
            self.assertEqual(convert(dump(dict(action=k))).action_type,v)
        for app in ['contacts','pro expense']:
            self.assertEqual(convert(dump(dict(action='open_app',app_name=app))).app_name,app)
    def test_reject(self):
        for s in ['{"action":"click"}','{"action":"click","x":1.1,"y":0}', '{"action":"back","action":"wait"}','{"kind":"type","text":"OK"}','{"action":"open_app","app_name":"Mail"}','{"action":"type","text":""}','{"action":"status"}','{"action":"scroll","direction":"none"}']:
            with self.assertRaises(ValueError):convert(s)
    def test_tasks(self):
        paths=['env/json_action.py','env/actuation.py','env/device_constants.py','task_evals/task_eval.py','task_evals/single/contacts.py','task_evals/single/expense.py','registry.py','task_evals/common_validators/contacts_validators.py','env/setup_device/apps.py']
        sources={p:(aw/p).read_text() for p in paths}
        for task in ['ContactsAddContact','ContactsNewContactDraft','ExpenseAddSingle']:self.assertIn(task,sources['registry.py'])
        self.assertIn('adb_utils.press_enter_button',sources['env/actuation.py'].split("elif action.action_type == 'input_text':")[1].split("elif action.action_type == 'keyboard_enter':")[0])
        put(W/'android_source.json',dict(revision=read(Q/'net/aw.json')['sha'],hashes={p:digest(aw/p) for p in paths},source_archive=digest(Q/'net/aw.tgz'),apps=['contacts','pro expense'],profiles=['ContactsAddContact','ContactsNewContactDraft','ExpenseAddSingle'],api=33,avd='AndroidWorldAvd',language='en-US',clock='2023-10-15T15:34:00Z',resolution=[1080,2400],limit=30),True)
if __name__=='__main__':unittest.main()
