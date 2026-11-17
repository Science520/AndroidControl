import copy
import pytest
from validate_review import convert_task

def fixture(status):
 e={'example_id':'synthetic','instruction':'Click target','image_sha256':'a'*64,'instruction_sha256':'b'*64,'original_size':[100,200],'served_image':'/synthetic.png'}
 r=[{'from_name':'regions','id':'r','type':'rectanglelabels','original_width':100,'original_height':200,'value':{'x':10,'y':10,'width':20,'height':10,'rectanglelabels':['visual_target_region']}}]
 for n,v in [('region_status',status),('decision',['approved']),('contrast',['object']),('functional_coverage',['not_assessed'])]:r.append({'from_name':n,'value':{'choices':v}})
 r.append({'from_name':'notes','value':{'text':['Clear visible target; cannot test interaction.']}})
 t={'data':{k:e[k] for k in ['example_id','instruction','image_sha256','instruction_sha256']},'annotations':[{'completed_by':1,'created_at':'synthetic','updated_at':'synthetic','result':r}]};t['data']['image']=e['served_image'];return t,e

def test_identified_and_not_testable_coexist():
 t,e=fixture(['visually_identified','not_testable']);before=copy.deepcopy(t);r=convert_task(t,e)
 assert r['visual_identification_status']=='visually_identified' and r['region_status']=='not_testable'
 assert r['verified_action_region']==[] and r['decision']=='approved' and t==before
@pytest.mark.parametrize('status',['visually_identified','not_testable','ambiguous'])
def test_legacy_single_status_preserved(status):
 t,e=fixture([status]);r=convert_task(t,e);assert r['recorded_region_status']==[status]
@pytest.mark.parametrize('choices',[['not_testable','interaction_verified'],['visually_identified','not_testable','ambiguous'],['visually_identified','visually_identified']])
def test_contradictory_action_status_rejected(choices):
 t,e=fixture(choices)
 with pytest.raises(ValueError):convert_task(t,e)
