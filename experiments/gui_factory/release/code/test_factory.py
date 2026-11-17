import copy,json,tempfile,unittest
from pathlib import Path
from common import *
from adapters import amex_sample,validate_row,androidcontrol
class Contracts(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.rev=json.loads((BASE/'datasets/discovery/Yuxiang007--AMEX/metadata.json').read_text())['sha'];cls.rows=list(amex_sample(BASE/'datasets/amex_sample'/cls.rev))
 def test_common_required(self):
  r=copy.deepcopy(self.rows[0]);del r['license']
  with self.assertRaises(ValueError):validate_row(r)
 def test_no_automatic_approval(self):
  r=copy.deepcopy(self.rows[0]);r['provenance']['human_approved']=True
  with self.assertRaises(ValueError):validate_row(r)
 def test_source_dimensions(self):
  r=copy.deepcopy(self.rows[0]);r['screenshot']['width']=1
  with self.assertRaises(ValueError):validate_row(r)
 def test_source_hash(self):
  r=copy.deepcopy(self.rows[0]);r['screenshot']['sha256']='0'*64
  with self.assertRaises(ValueError):validate_row(r)
 def test_terminal_not_fabricated(self):
  self.assertIsNone(self.rows[-1]['next_screenshot']);self.assertEqual(self.rows[-1]['action']['action'],'TASK_COMPLETE')
 def test_raw_gesture_preserved(self):
  self.assertEqual(self.rows[0]['action']['touch_coord'],[744,2020]);self.assertEqual(self.rows[0]['action']['lift_coord'],[746,1231])
 def test_unknown_split(self):
  self.assertTrue(all(r['split']=='unassigned' for r in self.rows))
 def test_heldout_guard(self):
  guard=json.loads((BASE/'datasets/unified_v1/split_guard.json').read_text());rows=list(readl(BASE/'datasets/unified_v1/pilot.jsonl'))
  self.assertTrue(all(r['split']!='test' for r in rows));self.assertTrue(all(r['dataset_id']!='androidcontrol' or r['episode_id'] not in guard['excluded_androidcontrol_episodes'] for r in rows))
 def test_source_alignment(self):
  for i in range(4):self.assertEqual(self.rows[i]['next_screenshot'],self.rows[i+1]['screenshot'])
 def test_atomic_write_concurrency(self):
  import concurrent.futures
  with tempfile.TemporaryDirectory(dir=BASE/'queue') as d:
   p=Path(d)/'status.json'
   with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(lambda i:save(p,{'i':i}),range(30)))
   self.assertIn(json.loads(p.read_text())['i'],range(30))
 def test_queue_spec_cannot_silently_change(self):
  import jobs
  with tempfile.TemporaryDirectory(dir=BASE/'queue') as d:
   old=jobs.DB;jobs.DB=Path(d)/'test.sqlite3';spec={'id':'test','class':'unit','argv':['false']};jobs.submit(spec)
   with self.assertRaises(ValueError):jobs.submit({**spec,'argv':['true']})
   jobs.DB=old
if __name__=='__main__':unittest.main(verbosity=2)
