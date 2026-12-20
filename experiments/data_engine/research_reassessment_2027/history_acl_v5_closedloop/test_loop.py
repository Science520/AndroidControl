import sys,json,tempfile,unittest,types
from pathlib import Path
from unittest.mock import patch
import numpy as np
import episodes as e
from actions import command

class Pilot(unittest.TestCase):
    def test_scope(self):
        for item in [dict(action='home'),dict(action='click',x=.3,y=0),
                     dict(action='open_app',app_name='Browser'),
                     dict(action='type',text='bad;echo')]:
            self.assertIsNone(command(item,e.d.CONTACT))
        self.assertEqual(command(dict(action='type',text='Ava Example'),e.d.CONTACT),
                         ['input','text','Ava%sExample'])

    def test_feedback(self):
        # Stored model output is only a fixture, no device interaction.
        choice=json.loads((e.P/'smoke.out').read_text().splitlines()[0])
        frames=[]
        def ask(proc,r):
            frames.append(np.load(r['frame'])[0,0,0])
            if len(frames)>1:self.assertEqual(r['history'],[choice['action']])
            return choice
        image=np.zeros((8,8,3),np.uint8)
        scores=iter([0,1])
        task=types.SimpleNamespace(goal='synthetic',is_successful=lambda _:next(scores))
        with tempfile.TemporaryDirectory() as temp,patch.object(e,'log'),patch.object(e,'ask',ask),\
             patch.object(e.d,'safe'),patch.object(e.d,'focus',return_value=True),\
             patch.object(e.d,'adb',return_value=b'') as spy,patch.object(e.aw,'shot',return_value=image+1),patch.object(e.time,'sleep'):
            status=e.episode(None,None,task,'contacts',e.d.CONTACT,'fixed','Taab',image,Path(temp))
            self.assertEqual(status,('success',1))
            self.assertEqual(frames,[0,1])
            self.assertEqual(spy.call_count,2)
            self.assertEqual(spy.call_args.args[:3],('shell','input','tap'))

if __name__=='__main__':unittest.main()
