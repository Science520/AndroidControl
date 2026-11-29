"""Exact-prompt reuse of archived checkpoints on newly selected pilot groups.
This is retrospective subset analysis, not new generations or independent replication.
"""
import ast,collections,hashlib,json,logging,pathlib,sys
import numpy as np
from scipy.stats import bootstrap
HERE=pathlib.Path(__file__).resolve().parents[1];RR=HERE.parent;ROOT=HERE.parents[3]
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:[json.loads(l) for l in p.read_text().splitlines() if l.strip()]
sys.path.insert(0,str(RR/'cross_condition'))
import interventions as IV
# Import the exact frozen CPU scoring functions without importing torch or model libraries.
tree=ast.parse((RR/'lora/train_masked.py').read_text()); nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('valid','strict','score')]
import math
ns={'json':json,'math':math,'RADIUS':0.14};exec(compile(ast.Module(body=nodes,type_ignores=[]),'existing_frozen_scorer','exec'),ns)
def main():
    originals={r['source_id']:r for r in load(HERE/'data/originals.jsonl') if r['dataset_id']=='android_control' and r['audit_split']=='validation'}
    variants={r['record_id']:r for r in load(HERE/'data/counterfactual_records.jsonl')}
    base=RR/'stage3/dose_response/evals/ctx_20261128b'; results=[];inputs={}; summary={}
    source_rows={r['source_id']:r for r in load(RR/'stage3/dose_response/data/eval_validation.jsonl')}
    for sid,r in originals.items():
        assert all(r[k]==source_rows[sid][k] for k in ['screenshot','screenshot_sha256','goal','history','step_instruction','target'])
    mapping={'I0':'remove_goal_history_step_instruction','I1':'remove_history_step_instruction','I2':'remove_step_instruction'}
    for model in ['mix50','lowlevel']:
        bycell={}
        for cell,kind in mapping.items():
            scores=[]; perseed=[]
            for seed in [20261125,20261126,20261127]:
                p=base/f'predictions/{model}_seed{seed}/{cell}/validation.jsonl'; meta=json.loads(p.with_suffix('.meta.json').read_text())
                assert sha(p)==meta['predictions_sha256']
                for rel,want in meta['frozen_sha256'].items():assert sha(RR/'stage3/dose_response'/rel)==want
                inputs[str(p.relative_to(ROOT))]=sha(p)
                cp=RR/f'stage3/dose_response/runs/{model}_seed{seed}/checkpoint-02000'
                cm=json.loads((cp/'manifest.json').read_text());assert meta['adapter_sha256']==cm['files']['adapter_model.safetensors']
                assert sha(cp/'adapter_model.safetensors')==meta['adapter_sha256']
                preds={r['source_id']:r for r in load(p)}; acc=[]
                for sid,r in sorted(originals.items()):
                    v=variants[sid+'::'+kind]; visible={k:x for k,x in v['context'].items() if x is not None}
                    expected=IV.user_text(visible,cell);pred=preds[sid];assert pred['user_text']==expected and pred['user_text_sha256']==hashlib.sha256(expected.encode()).hexdigest()
                    try: parsed=ns['strict'](pred['raw_output']);ok=ns['score'](parsed,r['target'])[1]
                    except (ValueError,KeyError,TypeError):parsed=None;ok=False
                    acc.append(float(ok));results.append({'record_id':v['record_id'],'episode_id':r['episode_id'],'model':model,'seed':seed,'cell':cell,'step_correct':ok,'parsed':parsed,'prediction_source':str(p.relative_to(ROOT)),'prompt_verified':True,'new_generation':False})
                scores.append(acc);perseed.append(float(np.mean(acc)))
                logging.info('Reused %s seed %d %s: %d exact-prompt predictions',model,seed,cell,len(acc))
            # Exactly one pilot original per episode: each array element is one cluster, seeds averaged first.
            means=np.mean(scores,axis=0);ci=bootstrap((means,),np.mean,n_resamples=10000,method='percentile',random_state=20261129).confidence_interval
            bycell[cell]={'episodes':len(means),'mean':float(means.mean()),'ci95':[float(ci.low),float(ci.high)],'per_seed':perseed}
        summary[model]=bycell
    near_ids={r['source_id'] for r in load(HERE/'audit/android_control_near_duplicates.jsonl')}
    inherited_near=sorted(set(originals)&near_ids)
    out={'pilot_originals_near_old_training':len(inherited_near),'pilot_original_ids_near_old_training':inherited_near,'status':'retrospective_exact_prompt_reuse_only','new_generations':0,'gui_odyssey_evaluated':False,'new_conflict_variants_evaluated':False,'metrics':summary,'input_hashes':inputs,'inference_gpu_hours':0,'warning':'Previously observed validation outcomes, not confirmatory new evidence; original checkpoints retain original training exposure and any near-duplicate contamination.'}
    (HERE/'audit/existing_checkpoint_results.json').write_text(json.dumps(out,indent=2)+'\n')
    with (HERE/'data/reused_predictions.jsonl').open('w') as f:
        for r in results:f.write(json.dumps(r)+'\n')
    logging.info('Complete: %d reused predictions',len(results))
if __name__=='__main__':main()
