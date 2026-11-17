"""Export the frozen eligible AITW pool to the existing factory common schema."""
import collections,json,pathlib,shutil
import jsonschema
from adapters import validate_row
from common import ROOT,BASE,sha,save,jsonl,seal,log
P=BASE/'learning-20261117-v2';OUT=BASE/'datasets/aitw_learning_v2'
def adapt(r,bypath):
 def image(path):
  if path is None:return None
  x=bypath[path];return {'path':path,'sha256':x['screenshot_sha256'],'width':x['width'],'height':x['height']}
 return {'dataset_id':'aitw_general','source_id':'aitw:'+r['source_id'],'episode_id':r['episode_id'],'step_id':r['step_id'],'screenshot':image(r['screenshot']),'instruction':r['instruction'],'action':r['action'],'next_screenshot':image(r['next_screenshot']),'accessibility_tree':None,'app_id':r['app_id'],'split':r['split'],'source_hash':r['source_record_sha256'],'provenance':{'human_approved':False,'annotation_channel':'publisher_human_demonstration','training_record_id':r['source_id'],'source_shard':'gs://gresearch/'+r['source_object'],'record_index':r['source_record_index'],'full_shard_verified':True,'raw_rgb_sha256':r['raw_rgb_sha256'],'coordinate_system':'original normalized_yx_float, unchanged source action','instruction_scope':'source_episode_goal','instruction_sha256_raw_utf8':r['instruction_sha256'],'next_state_basis':'consecutive original step_ids in complete episode; null after terminal step','eligibility_manifest_sha256':sha(P/'data/eligibility.json'),'source_download_manifest_sha256':sha(P/'data/download_manifest.json')},'license':{'declared':'CC-BY-4.0','source':'https://github.com/google-research/google-research','evidence_sha256':sha(P/'evidence/google_research_README.md'),'attribution':'Rawles et al., Android in the Wild, NeurIPS2023'},'elements':[]}
def main():
 assert json.loads((P/'data/eligibility.json').read_text())['passed'];OUT.mkdir(exist_ok=False)
 rows=[json.loads(l) for s in ['train','validation'] for l in (P/f'data/eligible_{s}.jsonl').read_text().splitlines()];bypath={r['screenshot']:r for r in rows};schema=json.loads((BASE/'datasets/common_schema.json').read_text());adapted=[]
 log(f'1/3 common-schema conversion of {len(rows)} eligible source records; no test or teacher rows')
 for i,r in enumerate(rows):
  a=adapt(r,bypath);validate_row(a);jsonschema.validate(a,schema);adapted.append(a)
  if (i+1)%100==0:log(f'validated {i+1} source/image bindings')
 log('2/3 preserve original source instruction/action semantics and episode splits')
 jsonl(OUT/'records.jsonl',adapted);shutil.copyfile(__file__,OUT/'adapter.py');save(OUT/'coverage.json',{'records':len(adapted),'steps_by_split':dict(collections.Counter(r['split'] for r in adapted)),'pool':'A publisher human trajectories; not local human approvals','test_rows':0,'teacher_rows':0,'training_checkpoint_inputs_unchanged':True})
 log('3/3 seal common-schema manifest')
 seal(OUT,{'kind':'aitw-eligible-common-schema-v2','source_frozen_inputs_sha256':sha(P/'frozen_inputs.json'),'schema_sha256':sha(BASE/'datasets/common_schema.json'),'record_count':len(adapted)})
if __name__=='__main__':main()
