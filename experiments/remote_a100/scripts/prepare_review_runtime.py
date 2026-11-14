"""Preserve original state; make an isolated, relocatable remote review runtime."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
from datetime import datetime, timezone
import yaml

ROOT = Path(__file__).resolve().parents[3]
RUN = Path('/tmp/ac_remote_run_path').read_text().strip()
RUN = Path(RUN)

def log(stage):
    print(datetime.now(timezone.utc).isoformat(), stage, flush=True)

def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1024*1024), b''): h.update(b)
    return h.hexdigest()

log('preserve original source code and state hashes')
code = RUN / 'code_before'
code.mkdir(exist_ok=False)
for name in ('src', 'tests', 'docs', 'label_config', 'experiments/pilot_20'):
    shutil.copytree(ROOT/name, code/name, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache', 'runs', 'code_snapshots'))
for name in ('pyproject.toml', 'uv.lock', 'README.md'):
    shutil.copy2(ROOT/name, code/name)
originals = {}
for name in ('state', 'checkpoints', 'artifacts', 'backups', 'data/canonical'):
    log('hash original tree: '+name)
    for p in (ROOT/name).rglob('*'):
        if p.is_file(): originals[str(p.relative_to(ROOT))] = sha(p)
(RUN/'private/original_files.sha256.json').write_text(json.dumps(originals,indent=2)+'\n')
os.chmod(RUN/'private/original_files.sha256.json',0o600)
log(f'preserved {len(originals)} original file hashes')
rt = ROOT/'experiments/remote_a100/runtime/review'
rt.mkdir(mode=0o700,exist_ok=False)
shutil.copytree(ROOT/'state',rt/'state', ignore=shutil.ignore_patterns('*.sqlite3*','*.log','server.json','cli.lock'))
os.chmod(rt/'state/credentials.json',0o600)
source = sqlite3.connect(f'file:{ROOT}/state/label-studio/label_studio.sqlite3?mode=ro',uri=True)
dest = sqlite3.connect(rt/'state/label-studio/label_studio.sqlite3')
source.backup(dest)
assert dest.execute('pragma integrity_check').fetchone()[0] == 'ok'
dest.close();source.close()
log('SQLite online backup verified; original database untouched')
state_path = rt/'state/projects.json'
state = json.loads(state_path.read_text())
relocations=[]
for item in state.get('pilot_sessions',{}).values():
    old=item['path']; new=rt/'state/pilot_reviews'/Path(old).name
    assert new.is_dir()
    item['path']=str(new)
    relocations.append({'old':old,'new':str(new),'immutable_session_bytes_changed':False})
# Other original review/checkpoint metadata remains historical; no hashes rebased.
state_path.write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
config=yaml.safe_load((ROOT/'config.yaml').read_text())
config.update(data_root=str(ROOT/'data'),state_root='state',checkpoints_root='checkpoints',exports_root='exports',backups_root='backups',label_studio_url='http://127.0.0.1:8080')
(rt/'config.yaml').write_text(yaml.safe_dump(config))
(RUN/'evidence/remote_runtime.json').write_text(json.dumps({'runtime':str(rt),'relocations':relocations,'database_method':'SQLite online backup','original_db_sha256':sha(ROOT/'state/label-studio/label_studio.sqlite3'),'copied_db_sha256':sha(rt/'state/label-studio/label_studio.sqlite3')},indent=2)+'\n')
log('isolated review runtime prepared: '+str(rt))
