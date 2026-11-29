"""Seal completed local release. Excludes self-manifest and volatile bytecode only."""
import datetime,hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parents[1];ROOT=HERE.parents[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    required=['gui_odyssey_audit.md','counterfactual_data_design.md','counterfactual_quality_report.md','h4_reassessment.md','prior_work_update.md','algorithm_candidates.md','algorithm_design_proposal.md','minimal_experiment_plan.md','acl2027_research_proposal.md']
    assert all((HERE/p).is_file() for p in required)
    test=(HERE/'logs/validation.log').read_text();assert '\nOK\n' in test and 'FAILED' not in test
    existing=json.loads((HERE/'audit/input_hashes.json').read_text())
    for rel,h in existing.items():assert sha(ROOT/rel)==h,rel
    source_scripts=list((ROOT/'experiments/data_engine/second_dataset/gui_odyssey/scripts').glob('*.py'))+list((ROOT/'experiments/data_engine/second_dataset/gui_odyssey/scripts').glob('*.sh'))+list((ROOT/'experiments/data_engine/second_dataset/gui_odyssey/train').glob('*.py'))
    files={str(p.relative_to(HERE)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in sorted(HERE.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.name!='counterfactual_manifest.json' and p.suffix!='.pyc' and p.name!='seal.log'}
    stat=json.loads((HERE/'audit/pilot_statistics.json').read_text())
    m={'version':'stage4-pilot-v1','created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'source_verified_transformation_pilot; semantic_conflict_training_hold','statistics':stat,'sealed_test_labels_read':False,'new_model_generations':0,'new_training_runs':0,'gpu_hours':0,'label_studio_uploaded':False,'files':files,'preserved_input_hashes':existing,'reviewed_source_script_hashes':{str(p.relative_to(ROOT)):sha(p) for p in sorted(source_scripts)},'image_manifest':'audit/image_cache.jsonl','screenshot_storage':'Original local paths retained; byte/pixel/dHash receipts in image cache. No image edits.','limitations':['No independently verified visually plausible semantic-conflict groups','No validated semantic embeddings or functional equivalence labels','Pixel audit covers matched data and all GO dev-episode screens, not all unused train-pool or sealed images','Archived predictions are retrospective and retain original checkpoint training exposure'],'protocol_hashes':{p:sha(HERE/p) for p in ['h4_reassessment.md','gui_odyssey_evaluation_protocol.md','algorithm_design_proposal.md','minimal_experiment_plan.md']}}
    (HERE/'counterfactual_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
    print(f'Sealed {len(files)} artifacts / {stat["groups"]} groups / {stat["records"]} records; source input hashes unchanged.',flush=True)
if __name__=='__main__':main()
