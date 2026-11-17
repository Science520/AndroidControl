"""Synthetic contract fixtures only; never written to Label Studio or approved manifests."""
import copy,unittest
from review_ingest import validate_export
class ReviewContracts(unittest.TestCase):
 def setUp(self):
  self.data={'source_id':'synthetic-test-only','image':'fixture.png','instruction':'fixture','image_sha256':'x','instruction_sha256':'y'};self.expected={'synthetic-test-only':self.data};self.tasks=[{'id':-1,'data':self.data,'annotations':[{'id':-1,'completed_by':{'id':-1},'created_at':'2026-01-01T00:00:00Z','updated_at':'2026-01-01T00:00:00Z','result':[{'type':'choices','from_name':'decision','value':{'choices':['needs_context']}},{'type':'textarea','from_name':'notes','value':{'text':['synthetic fixture, not research evidence']}}]}]}]
 def test_context_without_box(self):self.assertEqual(validate_export(self.tasks,self.expected)[0]['functional_coverage'],'not_assessed')
 def test_approved_without_box_fails(self):
  self.tasks[0]['annotations'][0]['result'][0]['value']['choices']=['approved']
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_draft_fails(self):
  self.tasks[0]['drafts']=[{}]
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_multiple_submissions_fail(self):
  self.tasks[0]['annotations']*=2
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_prediction_fails(self):
  self.tasks[0]['predictions']=[{}]
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_source_change_fails(self):
  self.tasks=copy.deepcopy(self.tasks);self.tasks[0]['data']['instruction']='changed'
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_missing_reviewer_fails(self):
  del self.tasks[0]['annotations'][0]['completed_by']
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
 def test_boolean_geometry_fails(self):
  self.tasks[0]['annotations'][0]['result'].append({'from_name':'regions','type':'rectanglelabels','original_width':100,'original_height':100,'value':{'x':True,'y':1,'width':5,'height':5,'rectanglelabels':['visual_target_region']}})
  with self.assertRaises(ValueError):validate_export(self.tasks,self.expected)
if __name__=='__main__':unittest.main(verbosity=2)
