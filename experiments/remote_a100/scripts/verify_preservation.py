import json,hashlib,time,subprocess,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
RUN=Path(os.environ.get('AC_RUN_DIR') or Path('/tmp/ac_remote_run_path').read_text().strip())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def log(stage,**kw): print(json.dumps({'at':datetime.now(timezone.utc).isoformat(),'stage':stage,**kw}),flush=True)
initial=json.loads((RUN/'private/original_files.sha256.json').read_text())
changed=[]
for i,(rel,value) in enumerate(initial.items(),1):
 p=ROOT/rel
 if not p.is_file() or sha(p)!=value: changed.append(rel)
 if i%100==0:log('hash_recheck',checked=i,total=len(initial),changed=len(changed))
report={'checked_at':datetime.now(timezone.utc).isoformat(),'files_checked':len(initial),'changed':changed,'passed':not changed}
(RUN/'source_preservation.json').write_text(json.dumps(report,indent=2)+'\n')
log('source_preservation_verified',**report)
if changed:raise RuntimeError('Original source files changed; inspect preservation report')
