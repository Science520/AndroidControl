from pathlib import Path
from datetime import datetime,timezone
import os,json,subprocess,hashlib,shlex,shutil,re
out=Path(__file__).resolve().parent; root=Path.cwd(); tmux='/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux'
base=Path('/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan'); echo=base/'ECHO'; research=base/'chuangyi/pancancer_decoder'
def now(): return datetime.now(timezone.utc).isoformat()
def log(message): print(now(),message,flush=True)
def save(name,value,private=False):
    p=out/name
    with p.open('x') as f: json.dump(value,f,ensure_ascii=False,indent=2); f.write('\n')
    if private: p.chmod(0o600)
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def cmd(args):
    try:
        r=subprocess.run(args,text=True,capture_output=True,timeout=30); return {'argv':args,'exit':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    except (OSError,subprocess.TimeoutExpired) as e: return {'argv':args,'error':type(e).__name__}
def identity(p):
    stat=(p/'stat').read_text(); fields=stat[stat.rfind(')')+2:].split()
    return {'pid':int(p.name),'ppid':int(fields[1]),'state':fields[0],'start_ticks':int(fields[19]),'uid':p.stat().st_uid}
def argv(p): return [v.decode(errors='replace') for v in (p/'cmdline').read_bytes().split(b'\0') if v]
def redacted(args):
    result=[]; pending=False
    for a in args:
        if pending: result.append('[REDACTED]'); pending=False
        elif re.search(r'password|token|secret|api[_-]?key',a,re.I):
            result.append(a.split('=')[0]+'=[REDACTED]' if '=' in a else a); pending='=' not in a
        else: result.append(a)
    return result
log('Stage 1: capture all four GPUs and current tmux associations')
queries=[['nvidia-smi'],['nvidia-smi','--query-gpu=index,uuid,name,memory.total,memory.used,memory.free,utilization.gpu','--format=csv,noheader'],['nvidia-smi','--query-compute-apps=pid,gpu_uuid,process_name,used_memory','--format=csv,noheader']]
initial=[cmd(q) for q in queries]; save('gpu_initial.json',{'at':now(),'queries':initial})
panes=cmd([tmux,'list-panes','-a','-F','#S:#W #{pane_id} #{pane_pid} #{pane_tty}']); save('tmux_initial.json',panes)
log('Stage 2: inspect CUDA descriptors and verify source-defined workload roles')
allp={}; hidden=[]
for p in Path('/proc').iterdir():
    if not p.name.isdigit(): continue
    try:
        ident=identity(p); args=argv(p); cwd=os.readlink(p/'cwd'); devices=[]; logs={}
        for fd in (p/'fd').iterdir():
            try:
                link=os.readlink(fd)
                if '/dev/nvidia' in link: devices.append(link)
                if fd.name in ['0','1','2'] or link.endswith('.log'): logs[fd.name]=link
            except OSError: pass
        known=(cwd==str(echo) and any('python' in a for a in args[:1])) or (cwd==str(research) and any('python' in a for a in args[:1]))
        if not devices and not known: continue
        allp[ident['pid']]={**ident,'argv':args,'cwd':cwd,'executable':os.readlink(p/'exe'),'devices':sorted(set(devices)),'fd_logs':logs,'cgroup':(p/'cgroup').read_text(),'start_time':cmd(['ps','-p',p.name,'-o','lstart=']).get('stdout','').strip(),'namespace_pids':next((line.split(':',1)[1].strip() for line in (p/'status').read_text().splitlines() if line.startswith('NSpid:')),None)}
    except (OSError,ValueError): hidden.append(int(p.name))
holders=[x for x in allp.values() if 'scripts/gpu_utilization_supplement.py' in x['argv'] and x['cwd']==str(echo)]
assert len(holders)==1,'Unique original holder supervisor required'
holder=holders[0]; hp=holder['pid']
controller=[x for x in allp.values() if any(a.endswith('/tea_graph_survival_v1/controller.py') for a in x['argv'])]
assert len(controller)==1
controller=controller[0]
statepath=research/'reports/tea_graph_survival_v1/gpu_holder_state.json'; state=json.loads(statepath.read_text())
assert state['state']=='suspended' and state['owner_pid']==controller['pid']
for item in state['processes']:
    live=identity(Path('/proc')/str(item['pid']))
    assert live['start_ticks']==int(item['start_time']) and live['state']=='T'
    assert live['uid']==os.getuid()
log('Verified one original artificial-load service; five exact holder identities already suspended by genuine controller')
private=[]; public=[]
for x in sorted(allp.values(),key=lambda x:x['pid']):
    p=Path('/proc')/str(x['pid']); env=None
    if x['uid']==os.getuid(): env=dict(v.decode(errors='replace').split('=',1) for v in (p/'environ').read_bytes().split(b'\0') if b'=' in v)
    role='unknown'; evidence=[]
    if x['pid']==hp or (x['ppid']==hp and any('spawn_main' in a for a in x['argv'])):
        role='gpu_holder_keepalive'; evidence=['original ECHO script uses repeated random-matrix torch.mm; no scientific input/model/metrics','exact parent/child identities match genuine controller suspension record']
    elif x['ppid']==hp and any('resource_tracker' in a for a in x['argv']):
        role='resource_monitor'; evidence=['Python multiprocessing resource tracker for holder; no CUDA descriptors']
    elif x['pid']==controller['pid'] or any(a.endswith('/tea_graph_survival_v1/worker.py') for a in x['argv']):
        role='genuine_training_job'; evidence=['TEA-graph survival worker/controller source; real cohort/model/seed arguments and live experiment logs; PyTorch training with optimizer/checkpoints']
    x['classification']=role; x['evidence']=evidence
    parentpath=Path('/proc')/str(x['ppid'])
    try: parent={'identity':identity(parentpath),'argv':argv(parentpath)}
    except OSError: parent=None
    private.append({**x,'environment':env,'original_launch_command':shlex.join(x['argv']),'parent':parent,'tmux_association':'not a descendant of any current tmux pane; PPID 1/controller chain' if x['ppid'] in [1,hp,controller['pid']] else 'unverified'})
    public.append({**x,'argv':redacted(x['argv']),'gpu_assignment_environment':(env or {}).get('CUDA_VISIBLE_DEVICES'),'environment_values':'private manifest only','action':'none'})
save('private/restoration_manifest.json',{'created_at':now(),'hostname':os.uname().nodename,'holder_supervisor_pid':hp,'restoration_owner':controller['pid'],'holder_suspension_record':state,'tmux':panes,'processes':private,'original_holder_state':'already_SIGSTOP_by_genuine_controller','stop_authorized_scope':'confirmed holders only; no genuine workload interruption','action_taken':False,'stop_blocker':'Existing genuine controller retains old PID/start-time identities in memory and only SIGCONTs those identities; stopping/restarting holders would detach its restoration relationship. Storage quota capacity also unverified.','restoration_status':'No AndroidControl stop or restart performed; existing genuine-controller restoration relationship preserved.'},private=True)
save('classified_processes.json',{'created_at':now(),'processes':public,'unreadable_proc_entries':hidden,'host_pid_mapping':'Not proven; old kernel exposes no NSpid field. NVML host PIDs with Not Found remain unknown and are never signal targets.'})
save('private/genuine_controller_holder_state.json',state,private=True)
log('Stage 3: preserve holder source/configuration and relevant logs privately')
sources=[echo/'scripts/gpu_utilization_supplement.py',echo/'reports/spatial_translation/gpu_utilization_supplement.json',statepath,research/'experiments/hiseqgpt_survival_v1/gpu_holders.py',research/'experiments/tea_graph_survival_v1/controller.py',research/'experiments/tea_graph_survival_v1/worker.py',research/'experiments/tea_graph_survival_v1/training.py',research/'experiments/tea_graph_survival_v1/study.py']
(out/'private/configuration').mkdir(mode=0o700); records=[]
for i,p in enumerate(sources):
    if p.exists():
        dest=out/'private/configuration'/f'{i}-{p.name}'; shutil.copy2(p,dest); dest.chmod(0o600)
        records.append({'original_path':str(p),'preserved_path':str(dest),'sha256':sha(dest)})
logpaths=[echo/'logs/gpu_utilization_supplement.log',research/'logs/tea_graph_survival_v1/controller.log']
for x in public:
    if x['classification']=='genuine_training_job' and x['fd_logs'].get('1'): logpaths.append(Path(x['fd_logs']['1']))
for i,p in enumerate(dict.fromkeys(logpaths)):
    if p.is_file():
        stat=p.stat()
        with p.open('rb') as f: f.seek(max(0,stat.st_size-65536)); tail=f.read(65536)
        dest=out/'private/configuration'/f'log-{i}.tail'; dest.write_bytes(tail); dest.chmod(0o600)
        records.append({'original_log_path':str(p),'observed_size':stat.st_size,'tail_bytes':len(tail),'preserved_tail':str(dest),'sha256':sha(dest),'complete_log_preserved_in_place':True})
save('private/configuration_manifest.json',records,private=True)
# Read-only search of holder launch references; no service manager commands that mutate state.
references=cmd(['rg','-n','-l','gpu_utilization_supplement|suspended_holders',str(echo/'scripts'),str(research/'experiments/tea_graph_survival_v1'),str(research/'experiments/hiseqgpt_survival_v1')])
save('holder_source_references.json',references)
log('Stage 4: verify unchanged process identities and take final GPU snapshot')
checks=[]
for x in public:
    try: current=identity(Path('/proc')/str(x['pid'])); same=current['start_ticks']==x['start_ticks']
    except OSError: current=None; same=False
    checks.append({'pid':x['pid'],'classification':x['classification'],'same_identity':same,'initial_state':x['state'],'final_state':current['state'] if current else None,'action':'none'})
assert all(x['same_identity'] for x in checks if x['classification']=='gpu_holder_keepalive')
assert json.loads(statepath.read_text())==state
final=[cmd(q) for q in queries]; save('gpu_final.json',{'at':now(),'queries':final})
save('lifecycle_actions.json',{'created_at':now(),'holder_actions':[],'genuine_workload_actions':[],'androidcontrol_cuda_processes':[],'process_verification':checks,'original_supervision_state_unchanged':True,'holder_restart_count':0,'restoration_pending_from_androidcontrol':False,'experiments_started':False,'quota_available_bytes':None,'storage_destination':str(root/'experiments/remote_a100/runtime/models')})
log('Inspection complete: no signals sent, no CUDA workload launched, original controller/holder restoration relationship preserved')
