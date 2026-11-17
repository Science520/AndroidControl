import copy,json,unittest,xml.etree.ElementTree as ET
from prepare import O,P,F
from reconcile import validate,project
a=json.loads((O/'checkpoint/native_tasks.json').read_text());p=json.loads((O/'checkpoint/reconciliation.json').read_text());m=json.loads((P/'candidate_manifest.json').read_text())
class Tests(unittest.TestCase):
 def test_authorized_projection(self):
  original=copy.deepcopy(a);pt,r=validate(a,p,m);self.assertEqual(a,original);self.assertEqual(r['approved'],19);self.assertTrue(r['coverage_gate_passed']);self.assertFalse(r['inference_authorized']);self.assertEqual(pt[0]['annotations'][0]['id'],58);self.assertEqual(r['records'][8]['decision'],'needs_context');self.assertEqual(sum(len(t['annotations']) for t in a),21);self.assertEqual(len(a[0]['drafts']),1)
 def test_reject_geometry_change(self):
  x=copy.deepcopy(a);x[0]['annotations'][1]['result'][0]['value']['x']+=1
  with self.assertRaises(ValueError):project(x,p)
 def test_reject_earlier_source(self):
  x=copy.deepcopy(p);x['operations'][0]['source_annotation_id']=57
  with self.assertRaises(ValueError):project(a,x)
 def test_reject_automatic_approval76(self):
  x=copy.deepcopy(p);x['operations'][8]['changes']['decision']=['approved']
  with self.assertRaises(ValueError):project(a,x)
 def test_reject_functional_claim(self):
  x=copy.deepcopy(p);x['operations'][1]['changes']['functional_coverage']=['partial']
  with self.assertRaises(ValueError):project(a,x)
 def test_reject_draft_deletion(self):
  x=copy.deepcopy(a);x[0]['drafts']=[]
  with self.assertRaises(ValueError):project(x,p)
 def test_reject_missing_task(self):
  with self.assertRaises(ValueError):project(a[:-1],p)
 def test_reject_provenance_mutation(self):
  x=copy.deepcopy(a);x[1]['annotations'][0]['completed_by']['id']=999
  with self.assertRaises(ValueError):project(x,p)
 def test_missing_instruction_hash(self):
  x=copy.deepcopy(a);x[1]['data']['instruction_sha256']='0'*64
  with self.assertRaises(ValueError):validate(x,p,m)
 def test_form_controls_unchanged(self):
  before=ET.fromstring((F/'label_config.xml').read_text());after=ET.fromstring((O/'label_config.xml').read_text())
  for name in ['regions','region_status','functional_coverage','decision','contrast','notes','interaction_evidence']:
   self.assertEqual(ET.tostring(before.find(f".//*[@name='{name}']")).strip(),ET.tostring(after.find(f".//*[@name='{name}']")).strip())
  cov=after.find(".//*[@name='functional_coverage']");self.assertEqual(cov.attrib['choice'],'single');self.assertIn('not_assessed',[c.attrib['value'] for c in cov]);self.assertNotIn('visibleWhen',cov.attrib)
if __name__=='__main__':unittest.main(verbosity=2)
