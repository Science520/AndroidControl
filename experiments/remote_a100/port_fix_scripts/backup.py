import os,sys,json,hashlib,sqlite3,shutil,subprocess
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
PID=118656
p=Path('/proc')/str(PID)
assert p.stat().st_uid==os.getuid()
args=(p/'cmdline').read_bytes().decode().split('\0')[:-1]
assert args[1]==str(ROOT/'experiments/remote_a100/runtime/review-env/bin/label-studio')
assert args[2:]==['start','--no-browser','--internal-host','127.0.0.1','--port','8080','--enable-legacy-api-token','--log-level','WARNING']
env=dict(x.split('=',1) for x in (p/'environ').read_bytes().decode().split('\0') if '=' in x)
db=Path(env['LABEL_STUDIO_DATABASE_NAME'])
assert db==ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3'
run=ROOT/'experiments/remote_a100'/('port-fix-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ'))
run.mkdir(exist_ok=False);(run/'private').mkdir(mode=0o700);(run/'logs').mkdir()
Path('/tmp/ac_port_fix_run').write_text(str(run))
def dump(path,value,mode=0o600):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
 with os.fdopen(fd,'w') as f:json.dump(value,f,indent=2);f.write('\n')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
print(datetime.now(timezone.utc).isoformat(),'verified original remote process; saving private launch state',flush=True)
launch={'pid':PID,'uid':p.stat().st_uid,'gid':p.stat().st_gid,'starttime_ticks':(p/'stat').read_text().split()[21],
 'args':args,'environment':env,'cwd':os.readlink(p/'cwd'),'exe':os.readlink(p/'exe')}
dump(run/'private/original_launch.json',launch)
for name in ['experiments/remote_a100/scripts/start_review.sh','experiments/remote_a100/runtime/review/config.yaml','src/androidcontrol_annotation/service.py']:
 dest=run/'private'/Path(name).name;shutil.copy2(ROOT/name,dest);os.chmod(dest,0o600)
stat=db.stat(); original={'path':str(db),'bytes':stat.st_size,'sha256':sha(db),'mode':oct(stat.st_mode&0o777),'uid':stat.st_uid,'gid':stat.st_gid,'inode':stat.st_ino}
source=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
assert source.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
backup=run/'private/label_studio.sqlite3.backup'
fd=os.open(backup,os.O_CREAT|os.O_EXCL|os.O_WRONLY,stat.st_mode&0o777);os.close(fd)
target=sqlite3.connect(backup)
source.backup(target,pages=128,sleep=0.1)
assert target.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
target.close();source.close();os.chmod(backup,stat.st_mode&0o777)
assert backup.stat().st_uid==stat.st_uid and backup.stat().st_gid==stat.st_gid
record={'at':datetime.now(timezone.utc).isoformat(),'original_database':original,'backup':str(backup),'backup_sha256':sha(backup),
 'backup_bytes':backup.stat().st_size,'backup_integrity':'ok','backup_method':'sqlite3.Connection.backup from read-only source',
 'old_pid':PID,'old_host':env['LABEL_STUDIO_HOST'],'desired_browser_host':'http://127.0.0.1:8081','listener':'127.0.0.1:8080',
 'old_command':args,'private_launch_file':str(run/'private/original_launch.json')}
dump(run/'backup_manifest.json',record,0o644)
print(datetime.now(timezone.utc).isoformat(),'SQLite backup verified; original database not replaced',flush=True)
print(json.dumps({'run':str(run),'backup':str(backup),'sha256':record['backup_sha256']},indent=2))
