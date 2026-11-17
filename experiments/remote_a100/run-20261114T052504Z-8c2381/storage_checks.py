import json,os,subprocess,shutil
from pathlib import Path
from datetime import datetime,timezone
out=Path(__file__).resolve().parent; root=Path.cwd(); science=root.parent; dest=root/'experiments/remote_a100/runtime/models'
def log(s): print(datetime.now(timezone.utc).isoformat(),s,flush=True)
log('Inspect exact Projects-HDD destination; personal quota unknown under user-revised policy')
results=[]
for args in [['df','-h',str(dest)],['df','-i',str(dest)],['df','-T',str(dest)],['findmnt','-T',str(dest),'-o','TARGET,SOURCE,FSTYPE,OPTIONS'],['du','-x','-B1','--max-depth=1',str(science)]]:
    log('Running '+str(args))
    p=subprocess.run(args,capture_output=True,text=True)
    results.append({'command':args,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
    if p.returncode: raise RuntimeError('Storage inspection command failed; inspect evidence')
    print(p.stdout,flush=True)
existing=[{'path':str(p.relative_to(dest)),'size':p.stat().st_size} for p in sorted(dest.rglob('*')) if p.is_file()]
st=os.statvfs(dest)
record={'at':datetime.now(timezone.utc).isoformat(),'destination':str(dest),'quota':'unknown','user_policy':'Proceed on actual writable Projects-HDD filesystem capacity; preserve partials and stop on quota/ENOSPC errors. No Home storage.','filesystem_available_bytes':st.f_bavail*st.f_frsize,'available_inodes':st.f_favail,'commands':results,'existing_models_and_partials':existing,'quota_tools':{k:shutil.which(k) for k in ['quota','mmlsquota','lfs']}}
with (out/'storage_before.json').open('x') as f: json.dump(record,f,indent=2)
log('Storage inspection recorded; transfer still requires downloader write/capacity/inode gate')
