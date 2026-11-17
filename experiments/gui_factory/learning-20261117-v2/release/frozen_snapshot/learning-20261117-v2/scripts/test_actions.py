import unittest
from train_bc import target,strict
class ActionTests(unittest.TestCase):
 def test_yx_to_xy(self):self.assertEqual(target({'action':{'action_type':4,'yx_touch':[.2,.7],'yx_lift':[.9,.4]}}),{'action':'gesture','touch':[.7,.2],'lift':[.4,.9]})
 def test_type_exact(self):self.assertEqual(target({'action':{'action_type':3,'type_action':'  Hi世界\n'}})['text'],'  Hi世界\n')
 def test_invalid_never_repaired(self):
  for raw in ['{"action":"back","action":"home"}','```json\n{"action":"back"}\n```','{"action":"gesture","touch":[-0.1,0],"lift":[0,0]}','{"action":"gesture","touch":[true,0],"lift":[0,0]}','{"action":"gesture","touch":[NaN,0],"lift":[0,0]}','{"action":"back","extra":0}']:
   with self.assertRaises(ValueError):strict(raw)
 def test_status_separate(self):
  self.assertEqual(target({'action':{'action_type':10}}),{'action':'complete'});self.assertEqual(target({'action':{'action_type':11}}),{'action':'impossible'})
if __name__=='__main__':unittest.main()
