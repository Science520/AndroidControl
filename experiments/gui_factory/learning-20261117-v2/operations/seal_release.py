import datetime,hashlib,json,os,pathlib,shutil,subprocess,time
P=pathlib.Path(__file__).resolve().parents[1];ROOT=P.parents[2];F=P.parent

def log(s):print(datetime.datetime.now(datetime.timezone.utc).isoformat(),s,flush=True)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
log('1/6 verify completed training, checkpoint state and resource restoration')
assert (P/'release/checkpoint_verification.json').exists()
for mode in ['smoke','b1']:
 assert json.loads((P/f'runs/{mode}/result.json').read_text())['completed']
 assert json.loads((P/f'leases/{mode}-v1/restoration_report.json').read_text())['verified']
log('2/6 archive and verify frozen code/data identities')
m=json.loads((P/'frozen_inputs.json').read_text());snap=P/'release/frozen_snapshot'
for name,h in m['files'].items():
 source=F/name;assert sha(source)==h,name;dest=snap/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);assert sha(dest)==h
for source in (F/'resource_manager/v2').glob('*.py'):
 dest=P/'release/controller_v2'/source.name;dest.parent.mkdir(exist_ok=True);shutil.copyfile(source,dest)
log('3/6 verify historical release, protected research evidence and original model weights')
old=json.loads((F/'artifact_manifest.json').read_text())
for r in old['files']:assert sha(F/r['path'])==r['sha256'],r['path']
protected=json.loads((F/'inventory/preservation.json').read_text())
for name,h in protected.items():assert sha(ROOT/name)==h,name
model=json.loads((F/'registry/encoders.json').read_text())['encoders'][0]
for r in model['files']:assert sha(pathlib.Path(model['path'])/r['path'])==r['sha256'],r['path']
save(P/'release/preservation_final.json',{'previous_release_files_unchanged':len(old['files']),'historical_files_unchanged':len(protected),'original_model_files_unchanged':len(model['files']),'model_revision':model['revision']})
log('4/6 snapshot live queue, utilization and storage accounting')
shutil.copyfile(F/'job_status.json',P/'release/job_status_snapshot.json')
end=datetime.datetime.now(datetime.timezone.utc).isoformat();start='2026-11-17T07:30:00'
with (P/'release/gpu_utilization.jsonl').open('w') as out:
 for line in (F/'logs/gpu_utilization.jsonl').read_text().splitlines():
  d=json.loads(line)
  if start<=d['at']<=end:out.write(line+'\n')
state=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,memory.used,utilization.gpu','--format=csv'],text=True);(P/'release/gpu_final.csv').write_text(state)
seen=set();unique=0;allocated=0
for root in [P,F/'learning-20261117']:
 for p in root.rglob('*'):
  if not p.is_file():continue
  s=p.stat();key=(s.st_dev,s.st_ino)
  if key not in seen:unique+=s.st_size;allocated+=s.st_blocks*512;seen.add(key)
save(P/'release/storage_accounting.json',{'unique_inode_apparent_bytes_two_rounds':unique,'unique_inode_allocated_bytes_two_rounds':allocated,'shared_free_bytes':shutil.disk_usage(P).free,'personal_quota':'unavailable','source_payload_bytes':2146460533,'source_payload_cap_bytes':2*1024**3,'snapshot_at':end})
log('5/6 hash all static release artifacts, including source data and checkpoints')
files=[]
for i,p in enumerate(sorted(P.rglob('*'))):
 if not p.is_file() or '__pycache__' in p.parts or p.name=='artifact_manifest.json':continue
 files.append({'path':str(p.relative_to(P)),'bytes':p.stat().st_size,'sha256':sha(p)})
 if len(files)%1000==0:log(f'hash progress {len(files)} files')
manifest={'kind':'gui-learning-bounded-b1-release-v2','created_at':end,'files':files,'research_status':'B1 completed; policy insufficient; distinct-instruction selection infeasible; no test/pilot release','private_paths':'private/ and leases/ original-state files may contain sensitive operational data; do not publish'}
manifest['manifest_id']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest();save(P/'artifact_manifest.json',manifest)
log('6/6 seal generated reports/checkpoints/code; source hard-linked images/shards left untouched')
for folder in ['reports','runs','release','operations','scripts','selection','annotation_queue']:
 for p in (P/folder).rglob('*'):
  if p.is_file() and '__pycache__' not in p.parts:p.chmod(0o400 if 'private' in p.name else 0o444)
(P/'artifact_manifest.json').chmod(0o444)
log(f'Release sealed: {len(files)} files; manifest_id={manifest["manifest_id"]}')
