import copy,hashlib,json
import pytest,jsonschema
from validate_review import validate_record,convert_task,SCHEMA

def base():
 return {'schema_version':'visual-action-regions-v1','example_id':'synthetic','image_sha256':'a'*64,'instruction_sha256':'b'*64,'original_size':[100,200],'decision':'approved','contrast':'object','visual_target_region':[10,20,30,40],'verified_action_region':[],'interaction_evidence':[],'region_status':'not_testable','functional_coverage':'not_assessed','notes':'Visible control; no matching interaction replay.','reviewer':'synthetic-test-only','submitted_at':'2026-11-14T00:00:00Z'}
def test_schema():jsonschema.Draft202012Validator.check_schema(SCHEMA)
def test_visual_approval_without_behavior():validate_record(base(),base())
@pytest.mark.parametrize('change',[{'visual_target_region':None},{'visual_target_region':[0,0,101,200]},{'visual_target_region':[0,0,0,20]},{'visual_target_region':[0,0,float('nan'),20]},{'region_status':'interaction_verified'},{'functional_coverage':'complete'}])
def test_rejects_bad_geometry_and_claims(change):
 r=base();r.update(change)
 with pytest.raises((ValueError,jsonschema.ValidationError)):validate_record(r,base())
def evidence_record(tmp_path):
 p=tmp_path/'trace.txt';p.write_text('SYNTHETIC FIXTURE ONLY');r=base();r.update(region_status='interaction_verified',functional_coverage='complete')
 e={'evidence_id':'e1','kind':'exact_state_replay','capture_identity':'SYNTHETIC version/state','before_image_sha256':'a'*64,'artifacts':[{'path':'trace.txt','sha256':hashlib.sha256(p.read_bytes()).hexdigest()}],'observed_result':'SYNTHETIC intended effect','supports_intended_action':True,'extent_basis':'systematic_region_replay','extent_justification':'SYNTHETIC extent check, not real evidence','reviewer':'synthetic-test-only'}
 r['interaction_evidence']=[e];r['verified_action_region']=[{'region_id':'r1','rectangle':[10,20,30,40],'control_identity':'synthetic','evidence_ids':['e1']}];return r
def test_region_evidence_binding(tmp_path):validate_record(evidence_record(tmp_path),base(),tmp_path)
@pytest.mark.parametrize('issue',['missing_reference','point_only','changed_hash','different_capture','outside_path'])
def test_rejects_unsupported_region(tmp_path,issue):
 r=evidence_record(tmp_path);e=r['interaction_evidence'][0]
 if issue=='missing_reference':r['verified_action_region'][0]['evidence_ids']=['missing']
 if issue=='point_only':e['extent_basis']='point_only'
 if issue=='changed_hash':e['artifacts'][0]['sha256']='0'*64
 if issue=='different_capture':e['before_image_sha256']='c'*64
 if issue=='outside_path':e['artifacts'][0]['path']='../trace.txt'
 with pytest.raises(ValueError):validate_record(r,base(),tmp_path)
def test_unsubmitted_task_cannot_pass():
 expected={**base(),'instruction':'Synthetic instruction','served_image':'/synthetic.png'}
 task={'data':{k:expected[k] for k in ['example_id','instruction','image_sha256','instruction_sha256']},'annotations':[]};task['data']['image']=expected['served_image']
 with pytest.raises(ValueError,match='submitted'):convert_task(task,expected)
