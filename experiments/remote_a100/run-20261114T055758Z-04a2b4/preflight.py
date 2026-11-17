from pathlib import Path
import json,hashlib,os,subprocess,shutil,sys
from common import verify_seal,load_jsonl,dump,sha256,seal,utcnow
from androidcontrol_annotation.io import Config,read_json
from androidcontrol_annotation.workflow import load_checkpoint
from androidcontrol_annotation.exporter import collect
from dataset import ExportContext,compact_group
from runtime import load_inputs
out=Path(__file__).resolve().parent; root=Path.cwd()
def log(s): print(utcnow(),s,flush=True)
def command(args):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=30); return {'args':args,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    except Exception as e: return {'args':args,'error':str(e)}
log('Stage 1: verify latest canonical checkpoint and sealed dataset')
previous=root/'experiments/remote_a100/run-20261114T045025Z-47df2e'; ds=previous/'dataset'
manifest=read_json(ds/'dataset_manifest.json'); cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
cp,meta=load_checkpoint(cfg,manifest['checkpoint_path'])
allcp=[(read_json(p/'checkpoint_manifest.json')['created_at'],p) for p in cfg.checkpoints_root.iterdir() if (p/'checkpoint_manifest.json').exists()]
assert max(allcp)[1].resolve()==cp
assert meta['checkpoint_id']==manifest['checkpoint_id']
verify_seal(ds)
official=root/'experiments/remote_a100/review-completed-20261114T045049.848086Z-fe24c6'; verify_seal(official/'audit')
groups=load_jsonl(ds/'groups.evaluator_only.jsonl'); inputs=load_inputs(ds/'model_inputs.jsonl',ds)
collected,queue,qa,_,_=collect(ExportContext(cfg,out/'collector_validation_state'),cp)
expected={g['group_id']:g for g in groups}; validated={g['group_id']:compact_group(g) for g in collected if g['group_id'] in expected}
assert validated==expected and len(groups)==19 and len(inputs)==76
for g in groups:
    assert sha256(ds/g['image'])==g['image_sha256']
    assert g['review']['status']=='approved' and g['review']['review_type']=='self_review'
    assert len(g['variants'])==4
lookup={g['group_id']+':'+v['variant_id']:(g['image'],v['instruction']) for g in groups for v in g['variants']}
for r in inputs:
    assert set(r['input'])=={'raw_screenshot','current_instruction'}
    assert (r['input']['raw_screenshot'],r['input']['current_instruction'])==lookup[r['example_id']]
excluded=load_jsonl(official/'audit/exclusions.jsonl'); assert len(excluded)==1 and excluded[0]['source_task_id']==2 and excluded[0]['group_id'] not in expected
summary={'checkpoint_id':meta['checkpoint_id'],'checkpoint_path':str(cp),'dataset_path':str(ds),'approved_groups':19,'instructions':76,'episodes':len({g['episode_id'] for g in groups}),'screenshot_hashes_verified':19,'source_review_bindings':'revalidated by official collector; exported groups identical','excluded':excluded,'collector_qa':qa}
dump(out/'dataset_prerequisites.json',summary); log('Dataset passed: 19 groups, 76 instructions; Task 2 excluded; source/review bindings and screenshots verified')
log('Stage 2: independently rehash all model files against pinned upstream receipt')
dl=root/'experiments/remote_a100/run-20261114T052637Z-499086'; status=read_json(dl/'run_status.json'); model=Path(status['model_path']); receipt=read_json(model/'VERIFIED.json')
assert sha256(model/'VERIFIED.json')==status['verification_manifest_sha256']
assert receipt['revision']=='66285546d2b821cf421d4f5eb2576359d3770cd3'
upstream=read_json(dl/'model_download_manifest.json')['models'][0]['files']; assert len(upstream)==len(receipt['files'])==13
for entry,saved in zip(upstream,receipt['files']):
    p=model/entry['path']; assert p.resolve().is_relative_to(model.resolve()) and p.stat().st_size==entry['bytes']
    digest=sha256(p); assert digest==saved['sha256']
    if entry['sha256']: assert digest==entry['sha256']
    if entry['git_blob']:
        h=hashlib.sha1(); h.update(('blob '+str(p.stat().st_size)+'\0').encode())
        with p.open('rb') as f:
            for chunk in iter(lambda:f.read(8388608),b''): h.update(chunk)
        assert h.hexdigest()==entry['git_blob']
    log('Verified '+entry['path'])
dump(out/'model_verification.json',{'status':'passed','model_path':str(model),'revision':receipt['revision'],'files':receipt['files'],'receipt_sha256':sha256(model/'VERIFIED.json')})
log('Stage 3: inspect environment and allocation without initializing CUDA')
envcode="import importlib.metadata as m,json,sys; names=['torch','torchvision','transformers','accelerate','qwen-vl-utils']; print(json.dumps({'python':sys.version,'executable':sys.executable,'packages':{n:next((d.version for d in m.distributions() if d.metadata['Name'].lower()==n),None) for n in names}}))"
env=command(['python','-B','-c',envcode]); dump(out/'environment_inventory.json',env)
gpus=command(['nvidia-smi','--query-gpu=index,uuid,name,memory.used,memory.free,utilization.gpu','--format=csv']); dump(out/'gpu_inventory.json',gpus)
processes=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    try:
        argv=(p/'cmdline').read_bytes().split(b'\0'); args=[a.decode(errors='replace') for a in argv if a]; cmd=' '.join(args)
        if not any(s in cmd for s in ['tea_graph_survival_v1/worker.py','tea_graph_survival_v1/controller.py','scripts/gpu_utilization_supplement.py']): continue
        stat=(p/'stat').read_text(); tail=stat[stat.rfind(')')+2:].split()
        environ=dict(s.split(b'=',1) for s in (p/'environ').read_bytes().split(b'\0') if b'=' in s)
        processes.append({'pid':int(p.name),'uid':p.stat().st_uid,'argv':args,'cwd':str((p/'cwd').resolve()),'state':tail[0],'parent':int(tail[1]),'start_ticks':tail[19],'gpu_assignment':environ.get(b'CUDA_VISIBLE_DEVICES',b'').decode(),'classification':'genuine_training_job' if 'tea_graph_survival' in cmd else 'gpu_holder_keepalive'})
    except (OSError,ValueError): pass
dump(out/'gpu_processes.json',processes)
schedulers={s:shutil.which(s) for s in ['squeue','sinfo','srun','qstat','bjobs']}; dump(out/'scheduler_inventory.json',schedulers)
workers=[p for p in processes if any('tea_graph_survival_v1/worker.py' in a for a in p['argv'])]
assert len(workers)==4, 'GPU process state changed; reinspect before concluding'
assert {p['gpu_assignment'] for p in workers}=={'0','1','2','3'}, 'GPU mapping changed; reinspect'
blocked={'status':'blocked_before_model_load','data_gate':'passed','model_integrity_gate':'passed','gpu_gate':'no_idle_allocated_gpu; all four assigned to genuine pancancer training','environment_gate':'no separate validated inference environment yet','model_loading':'not_run','smoke_test':'not_run','full_evaluation':'not_run','metrics':'not_computed','other_model_downloads':'not_started','training':'not_started','signals_sent':False,'holder_restoration':'no holders altered; existing genuine-controller suspension ownership preserved'}
dump(out/'run_status.json',blocked); dump(out/'qwen3b_smoke_test.json',{'status':'not_run','reason':blocked['gpu_gate']})
report=f"""# Qwen 3B evaluation prerequisite report

Run {out.name}, observed {utcnow()}.

Evaluation stopped before loading: every A100 is assigned to a genuine pancancer training worker. GPU identities/utilization and PID ownership are in gpu_inventory.json and gpu_processes.json. No job or holder was signaled, interrupted, resumed or restarted. The existing controller owns holder suspension/restoration. Free VRAM is not an idle allocation. A free dedicated A100 allocation is required to proceed under the user's instruction.

Canonical checkpoint: {meta['checkpoint_id']}. Latest checkpoint confirmed. Official collector revalidated source/review revision bindings and structural eligibility; its compact groups exactly match the existing sealed dataset. 19 approved groups, 76 instructions, {summary['episodes']} episodes; 19 screenshot hashes verified. Rejected Task 2 excluded. No annotation or canonical dataset was modified; collector revision bookkeeping was redirected to this run only.

All 13 Qwen files rehashed against the pinned manifest and upstream LFS SHA256/Git blob hashes. Revision {receipt['revision']}. Verification details: model_verification.json. Separate inference environment not yet created or validated; installed package inventory recorded without initializing CUDA. No other model downloaded.

Model loading: NOT RUN. Development smoke test: NOT RUN. Coordinate grounding: NOT RUN. Full evaluation: NOT RUN. No predictions, measured metrics, latency or memory benchmark exist; corresponding result CSVs/metrics are deliberately absent. No training launched. No prompt/adapter was frozen because development validation has not run.

## Resume condition

Provide an idle allocated A100, or allow the existing genuine controller to finish naturally and then recheck allocation and holder ownership. Do not terminate those workloads. After allocation: create an isolated inference environment, validate native Qwen processor/model and strict normalized JSON adapter on development-only examples, then freeze configuration and evaluate the existing approved dataset.

## Logs

`/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_eval`

`tail -n 80 {out}/logs/preflight.log`

`cat {out}/preflight.exit`
"""
(out/'REPORT.md').write_text(report)
(out/'model_comparison.md').write_text('Qwen 3B integrity passed; loading, smoke test and evaluation not run. No performance metrics available. Other models not downloaded.\n')
with (root/'PROJECT.md').open('a') as f: f.write('\n## '+utcnow()+' — Qwen evaluation prerequisite audit\n- Run '+str(out.relative_to(root))+': canonical 19 groups / 76 instructions / 15 episodes revalidated with official collector; screenshot and all 13 model hashes passed.\n- GPU gate blocks loading: all four GPUs assigned to genuine pancancer workers; no signals or holder changes. Separate inference environment not validated. No inference, metrics, extra model downloads or training.\n')
seal(out/'collector_validation_state')
files={str(p.relative_to(out)):sha256(p) for p in out.rglob('*') if p.is_file() and 'logs' not in p.relative_to(out).parts and p.name not in ['artifact_manifest.json','preflight.exit']}
dump(out/'artifact_manifest.json',{'at':utcnow(),'files':files,'scope':'static prerequisite artifacts; live logs and exit receipt retained separately'})
log('Prerequisite audit complete: dataset/model pass; GPU allocation gate blocked; no CUDA inference started')
