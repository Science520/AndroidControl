import json,os,signal,time,socket,subprocess,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
run=Path('/tmp/ac_port_fix_run').read_text().strip();run=Path(run)
launch=json.loads((run/'private/original_launch.json').read_text());manifest=json.loads((run/'backup_manifest.json').read_text())
def log(s):print(datetime.now(timezone.utc).isoformat(),s,flush=True)
assert (run/'preflight.exit').read_text().strip()=='0'
with Path(manifest['backup']).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==manifest['backup_sha256']
p=Path('/proc')/str(launch['pid'])
assert p.stat().st_uid==launch['uid'] and (p/'stat').read_text().split()[21]==launch['starttime_ticks']
assert (p/'cmdline').read_bytes().decode().split('\0')[:-1]==launch['args']
assert Path(launch['environment']['LABEL_STUDIO_DATABASE_NAME']).stat().st_ino==manifest['original_database']['inode']
tmux='/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux'
panes=subprocess.run([tmux,'list-panes','-a','-F','#{session_name}|#{window_name}|#{pane_id}|#{pane_pid}'],capture_output=True,text=True,check=True).stdout
assert f'ac_prepare|review_service|%6|{launch["pid"]}' in panes
(run/'tmux_before.txt').write_text(panes)
log(f'SIGTERM only verified remote Label Studio PID {launch["pid"]}')
os.kill(launch['pid'],signal.SIGTERM)
for _ in range(40):
 if not p.exists():break
 time.sleep(.5)
else:raise RuntimeError('Verified process did not exit after SIGTERM; no further signal sent')
with socket.socket() as s:assert s.connect_ex(('127.0.0.1',8080))!=0,'Port still occupied; refusing restart'
log('old process exited; port 8080 released')
# No existing panes are respawned/killed; only add the dedicated service window.
command=f'exec {ROOT}/experiments/remote_a100/runtime/review-env/bin/python -u -B {ROOT}/experiments/remote_a100/port_fix_scripts/launch_saved.py {run} >> {run}/logs/service.log 2>&1'
subprocess.run([tmux,'new-window','-t','ac_prepare','-n','review_service',command],check=True)
log('replacement remote service launched in dedicated ac_prepare:review_service')
import requests
for _ in range(60):
 try:
  if requests.get('http://127.0.0.1:8080/health',timeout=1).status_code==200:
   log('remote /health HTTP 200');break
 except requests.RequestException:pass
 time.sleep(.5)
else:raise RuntimeError('Service health not ready; inspect private-safe service log, do not reinitialize database')
new=json.loads((run/'new_process.json').read_text())
assert Path('/proc',str(new['pid'])).is_dir()
(run/'restart_result.json').write_text(json.dumps({'old_pid':launch['pid'],'new_pid':new['pid'],'signal':'SIGTERM','health_http':200,'at':datetime.now(timezone.utc).isoformat()},indent=2)+'\n')
