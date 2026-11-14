"""Append-only code/provenance snapshot; seal static artifacts, not live service logs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,importlib.metadata,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[3]
RUN=Path(os.environ.get('AC_RUN_DIR') or Path('/tmp/ac_remote_run_path').read_text().strip())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def dump(p,v):
 with p.open('x') as f:json.dump(v,f,indent=2);f.write('\n')
def log(s):print(datetime.now(timezone.utc).isoformat(),s,flush=True)
log('test completed-human-review gate against unsubmitted real tasks without writing decisions')
from androidcontrol_annotation.io import Config
from androidcontrol_annotation.pilot_review import finish_pilot_review
from common import verify_seal
cfg=Config(ROOT/'experiments/remote_a100/runtime/review/config.yaml')
review=json.loads((RUN/'review_project.json').read_text())
before=sorted(p.name for p in cfg.checkpoints_root.iterdir())
try:
 finish_pilot_review(cfg,review['session'])
except ValueError as exc:
 if 'unannotated' not in str(exc):raise
 gate={'passed':True,'reason':'unsubmitted_human_reviews_refused','exception':str(exc),'checkpoint_written':False}
else:raise AssertionError('Expected incomplete human reviews to block finalization')
assert before==sorted(p.name for p in cfg.checkpoints_root.iterdir())
dump(RUN/'evidence/completion_gate_verification.json',gate)
log('verify sealed audit and approved-only dataset')
verify_seal(RUN/'audit');verify_seal(RUN/'dataset')
log('snapshot exact changed and inherited code without credentials')
code=RUN/'code_snapshot';code.mkdir()
for rel in ['src','tests','docs','label_config','experiments/pilot_20','experiments/remote_a100/scripts','experiments/remote_a100/tests']:
 shutil.copytree(ROOT/rel,code/rel,ignore=shutil.ignore_patterns('__pycache__','.pytest_cache','runs','code_snapshots'))
for rel in ['pyproject.toml','uv.lock','README.md','PROJECT.md','experiments/remote_a100/requirements-inference.proposed.txt']:
 dest=code/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,dest)
shutil.copy2(ROOT.parent/'requirement.md',code/'requirement.md')
changed=[]
for p in (code/'src').rglob('*.py'):
 old=RUN/'code_before'/p.relative_to(code)
 if not old.exists() or sha(old)!=sha(p):changed.append({'path':str(p.relative_to(code)),'before_sha256':sha(old) if old.exists() else None,'after_sha256':sha(p)})
packages={}
for name in ['label-studio','label-studio-sdk','pytest','Pillow','PyYAML']:
 try:packages[name]=importlib.metadata.version(name)
 except importlib.metadata.PackageNotFoundError:packages[name]=None
dump(RUN/'reproducibility_config.json',{'created_at':datetime.now(timezone.utc).isoformat(),'run':RUN.name,
 'git_head':subprocess.run(['git','rev-parse','HEAD'],cwd=ROOT,capture_output=True,text=True,check=True).stdout.strip(),
 'dirty_tree_preserved':True,'modified_source_files_this_task':changed,'python':sys.version,'python_executable':sys.executable,
 'review_packages':packages,'model_config':'code_snapshot/experiments/pilot_20/configs/models.yaml',
 'review_runtime_config':str(cfg.path),'human_review_project':review,'seeds':{'planned_training':[13,37,71],'bootstrap':20261113},
 'inference_performed':False,'prompt_selected_on_test_data':False,'GPU_assignments':[],
 'preparation_logs':'logs/','service_log_is_live':'logs/review_service.log'})
log('seal static files and verify exact SHA256 values')
files={}
for p in sorted(RUN.rglob('*')):
 rel=p.relative_to(RUN)
 if not p.is_file() or rel.parts[0] in {'logs','private','pytest_baseline_cache','pytest_reconciliation_cache','pytest_download_cache'} or p.name in {'artifact_manifest.json','sealing.exit'} and p.parent==RUN:continue
 files[str(rel)]=sha(p)
manifest={'format':'remote-preparation-seal-v1','created_at':datetime.now(timezone.utc).isoformat(),'files':files,
 'exclusions':['logs/ (live service and append-only execution logs)','private/ (private preservation evidence)','pytest_*_cache/','sealing.exit'],
 'scope':'Static preparation artifacts. Historical audit and dataset also have their own verified seals.'}
dump(RUN/'artifact_manifest.json',manifest)
for rel,value in files.items():assert sha(RUN/rel)==value,rel
log('verified static artifact files: '+str(len(files)))
