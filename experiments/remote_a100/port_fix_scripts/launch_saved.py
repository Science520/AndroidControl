"""Launch the exact saved remote command/environment, changing only public host."""
import json,os,sys
from pathlib import Path
from datetime import datetime,timezone
run=Path(sys.argv[1]).resolve()
launch=json.loads((run/'private/original_launch.json').read_text())
assert os.getuid()==launch['uid']
assert Path(launch['environment']['LABEL_STUDIO_DATABASE_NAME']).is_file()
assert (run/'preflight.exit').read_text().strip()=='0'
env=launch['environment'].copy()
env['LABEL_STUDIO_HOST']='http://127.0.0.1:8081'
for k in ['TMUX','TMUX_PANE']:
 if k in os.environ:env[k]=os.environ[k]
record={'pid':os.getpid(),'launched_at':datetime.now(timezone.utc).isoformat(),'public_host':env['LABEL_STUDIO_HOST'],
 'command':launch['args'],'cwd':launch['cwd'],'changed_application_environment_keys':['LABEL_STUDIO_HOST']}
(run/'new_process.json').write_text(json.dumps(record,indent=2)+'\n')
print(record['launched_at'],'starting verified remote process',record['pid'],'public host',record['public_host'],flush=True)
os.chdir(launch['cwd'])
os.execve(launch['args'][0],launch['args'],env)
