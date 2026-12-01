"""CPU-only preparation. No Claude invocation or Label Studio mutation."""
import datetime,hashlib,json,logging,pathlib,random,shutil
H=pathlib.Path(__file__).resolve().parent;ST=H.parents[1];ROOT=ST.parents[3]
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 logging.info('Verify frozen Stage 4 release before reading allowed inputs')
 manifest=json.loads((ST/'counterfactual_manifest.json').read_text())
 for rel,v in manifest['files'].items():assert sha(ST/rel)==v['sha256'],rel
 tasks=json.loads((H.parent/'masked_tasks.json').read_text());assert len(tasks)==24
 images={p.name:p for p in (ROOT/'experiments/data_engine/data/android_control/images').glob('*/*.png')}
 out=H/'inputs';out.mkdir(exist_ok=True);rows=[]
 order=list(range(24));random.Random(20261201).shuffle(order)
 for i in order:
  d=tasks[i]['data'];rid=d['review_id'];assert rid.startswith('masked-')
  digest=d['image'].split('_')[-1].split('.')[0];src=images[digest+'.png'];assert sha(src)==digest
  dest=out/(rid+'.png')
  if dest.exists():assert sha(dest)==digest
  else:shutil.copyfile(src,dest)
  context=d['visible_context'];goal,history=context.removeprefix('Goal: ').split('\nPrevious observed actions:\n',1)
  rows.append({'review_id':rid,'screenshot':dest.name,'screenshot_sha256':digest,'goal':goal,'previous_actions':json.loads(history)})
  logging.info('Prepared %s; screenshot bytes verified',rid)
 (out/'tasks.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
 request=pathlib.Path('/home/shuhan/.codex/attachments/42261f8b-0350-42b7-8aec-4e3ab9ac5880/Pasted text.txt').read_text()
 instruction=request.split('Use this exact reviewer instruction:\n\n"',1)[1].split('"\n\n## PART 5',1)[0]
 (out/'reviewer_instruction.txt').write_text(instruction+'\n')
 names=['review_id','proposed_sufficiency_label','plausible_actions','preferred_action_description','evidence_from_screenshot','evidence_from_goal','evidence_from_history','ambiguity_reason','confidence','explanation']
 props={k:{'type':'string'} for k in names};props['plausible_actions']={'type':'array','items':{'type':'string'}}
 props['proposed_sufficiency_label']={'enum':['sufficient','partially_sufficient','insufficient','ambiguous','not_assessable']};props['confidence']={'enum':['high','medium','low']}
 (H/'response.schema.json').write_text(json.dumps({'type':'object','additionalProperties':False,'properties':props,'required':names},indent=2)+'\n')
 receipt={'status':'prepared_not_executed','model_id':'claude-opus-5-5','model_catalog_verified_authenticated':True,'claude_code_version':'2.1.325','human_review_completed':False,'human_review_status':'No matching project found in either known local Label Studio database; remote project location unresolved','ai_review_completed':False,'agreement_calculated':False,'disagreements_adjudicated':False,'samples_eligible':0,'presentation_seed':20261201,'tasks':24,'input_files':{p.name:sha(p) for p in sorted(out.iterdir())},'historical_artifacts_verified':len(manifest['files']),'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 (H/'ai_review_manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
 (H/'ai_model_metadata.json').write_text(json.dumps({'model_id':'claude-opus-5-5','verification':'Authenticated first-party GET /v1/models; no generation','cli_version':'2.1.325','noninteractive_flags':['--print','--output-format json','--json-schema','--no-session-persistence'],'generation_test_performed':False,'fallback_allowed':False},indent=2)+'\n')
 logging.info('Prepared 24 blind tasks; historical hashes intact; execution blocked')
if __name__=='__main__':main()
