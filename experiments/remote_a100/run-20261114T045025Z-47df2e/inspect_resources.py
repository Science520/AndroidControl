from pathlib import Path
from datetime import datetime,timezone
import os,sys,json,subprocess,shutil,uuid,re
out=Path(__file__).resolve().parent; dest=Path.cwd()/'experiments/remote_a100/runtime/models'; mount='/cpfs01/projects-HDD'
def log(s): print(datetime.now(timezone.utc).isoformat(),s,flush=True)
def save(name,obj):
    with (out/name).open('x') as f: json.dump(obj,f,indent=2); f.write('\n')
def command(args):
    try:
        p=subprocess.run(args,text=True,capture_output=True,timeout=30)
        return {'command':args,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    except (OSError,subprocess.TimeoutExpired) as e: return {'command':args,'unavailable':type(e).__name__}
log('Stage 1: filesystem, user/group quota clients, permissions and existing model files')
checks=[['df','-h',mount],['df','-i',mount],['df','-B1',mount],['df','-T',mount],['findmnt','-T',str(dest),'-o','TARGET,SOURCE,FSTYPE,OPTIONS'],['id'],['quota','-s'],['quota','-s','-u',str(os.getuid())],['quota','-s','-g',str(os.getgid())],['lfs','quota','-h','-u',str(os.getuid()),mount],['lfs','quota','-h','-g',str(os.getgid()),mount]]
results=[command(a) for a in checks]
cli={k:shutil.which(k) for k in ['quota','lfs','mmlsquota','beegfs-ctl','xfs_quota','squeue','sinfo','qstat','bjobs','nvidia-smi']}
v=os.statvfs(dest); existing=[]
for p in sorted(dest.rglob('*')):
    if p.is_file(): existing.append({'path':str(p.relative_to(dest)),'bytes':p.stat().st_size})
probe=dest/('.write-probe-'+uuid.uuid4().hex); content=b'AndroidControl storage permission probe\n'
with probe.open('xb') as f: f.write(content); f.flush(); os.fsync(f.fileno())
assert probe.read_bytes()==content
probe.unlink()
storage={'observed_at':datetime.now(timezone.utc).isoformat(),'destination':str(dest),'uid':os.getuid(),'gid':os.getgid(),'groups':os.getgroups(),'commands':results,'tools':cli,'filesystem_available_bytes':v.f_bavail*v.f_frsize,'filesystem_available_inodes':v.f_favail,'write_probe':'create/fsync/read/delete own probe passed','existing_model_files':existing,'verified_available_personal_quota_bytes':None,'quota_gate':'not_yet_verified'}
save('storage_evidence.json',storage)
for r in results: log('Command '+str(r['command'])+' -> '+str(r.get('exit',r.get('unavailable'))))
log('Filesystem available bytes='+str(storage['filesystem_available_bytes'])+'; personal quota not inferred from this value')
log('Stage 2: read GPU inventory and visible process ownership, without signaling any process')
gpu=[command(['nvidia-smi']),command(['nvidia-smi','--query-gpu=index,uuid,name,memory.total,memory.used,memory.free,utilization.gpu','--format=csv,noheader']),command(['nvidia-smi','--query-compute-apps=pid,gpu_uuid,process_name,used_memory','--format=csv,noheader'])]
save('gpu_inventory.json',{'observed_at':datetime.now(timezone.utc).isoformat(),'queries':gpu,'scheduler_tools':{k:cli[k] for k in ['squeue','sinfo','qstat','bjobs']}})
private=[]; public=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    try:
        args=[a.decode(errors='replace') for a in (p/'cmdline').read_bytes().split(b'\0') if a]
        if not args: continue
        uid=p.stat().st_uid
        cwd=os.readlink(p/'cwd')
        relevant=('pancancer_decoder' in cwd and any('python' in a for a in args[:1])) or any('gpu_utilization_supplement.py' in a for a in args) or ('/ECHO' in cwd and any('multiprocessing' in a for a in args))
        if not relevant: continue
        stat=(p/'stat').read_text(); tail=stat[stat.rfind(')')+2:].split(); ppid=int(tail[1]); start_ticks=int(tail[19])
        env=dict(x.decode(errors='replace').split('=',1) for x in (p/'environ').read_bytes().split(b'\0') if b'=' in x) if uid==os.getuid() else None
        fds={}
        for fd in (p/'fd').iterdir():
            try:
                link=os.readlink(fd)
                if fd.name in ['0','1','2'] or '/dev/nvidia' in link or link.endswith(('.log','.pt','.pth','.ckpt')): fds[fd.name]=link
            except OSError: pass
        parent=[a.decode(errors='replace') for a in (Path('/proc')/str(ppid)/'cmdline').read_bytes().split(b'\0') if a]
        record={'pid':int(p.name),'uid':uid,'ppid':ppid,'argv':args,'cwd':cwd,'start_ticks':start_ticks,'start_time':command(['ps','-p',p.name,'-o','lstart='])['stdout'].strip(),'environment':env,'parent_argv':parent,'fd_targets':fds,'cgroup':(p/'cgroup').read_text()}
        private.append(record)
        kind='candidate_gpu_holder' if ('/ECHO' in cwd) else 'training_or_controller'
        safe_args=[]; redact_next=False
        for arg in args:
            if redact_next: safe_args.append('[REDACTED]'); redact_next=False; continue
            if re.search(r'password|token|secret|api[_-]?key',arg,re.I):
                safe_args.append(arg.split('=')[0]+'=[REDACTED]' if '=' in arg else arg); redact_next='=' not in arg
            else: safe_args.append(arg)
        public.append({k:v for k,v in record.items() if k not in ['environment','argv','parent_argv']}|{'argv':safe_args,'classification_provisional':kind,'cuda_visible_devices':(env or {}).get('CUDA_VISIBLE_DEVICES'),'environment_variable_names':sorted((env or {}).keys()),'action':'none'})
    except (OSError,KeyError,ValueError): continue
save('private/process_restart_snapshots.json',private); os.chmod(out/'private/process_restart_snapshots.json',0o600)
save('gpu_process_inventory.json',{'observed_at':datetime.now(timezone.utc).isoformat(),'visible_relevant_processes':public,'actions_taken':[],'limitations':'nvidia-smi PIDs may be hidden by container namespace. Classifications require source/config inspection before any stop. Full private launch records are evidence, not a validated restart procedure.'})
log('Captured '+str(len(public))+' relevant visible processes; no signals sent; no CUDA contexts created')
