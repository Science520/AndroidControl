"""Validate preserved database and authenticated forwarded-origin behavior; no annotations submitted."""
import json,os,sqlite3,hashlib,re,subprocess
from pathlib import Path
from datetime import datetime,timezone
from html.parser import HTMLParser
from urllib.parse import urlparse
import requests
ROOT=Path(__file__).resolve().parents[3]
RUN=Path('/tmp/ac_port_fix_run').read_text().strip();RUN=Path(RUN)
original=json.loads((RUN/'private/original_launch.json').read_text())
manifest=json.loads((RUN/'backup_manifest.json').read_text())
new=json.loads((RUN/'new_process.json').read_text())
DB=Path(original['environment']['LABEL_STUDIO_DATABASE_NAME'])
def log(s):print(datetime.now(timezone.utc).isoformat(),s,flush=True)
def snapshot(db):
 c=sqlite3.connect(Path(db).as_uri()+'?mode=ro',uri=True)
 assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 tables={}
 for name,sql in c.execute("SELECT name,sql FROM sqlite_master WHERE type='table' ORDER BY name"):
  quoted='"'+name.replace('"','""')+'"'
  columns=[row[1] for row in c.execute('PRAGMA table_info('+quoted+')')]
  rows=c.execute('SELECT * FROM '+quoted).fetchall()
  hashes=sorted(hashlib.sha256(repr(row).encode()).hexdigest() for row in rows)
  tables[name]={'rows':len(rows),'sha256':hashlib.sha256(json.dumps([sql,hashes],sort_keys=True).encode()).hexdigest(),'columns':columns}
 c.close();return tables
log('compare every database table against consistent pre-change backup')
before=snapshot(manifest['backup']);after_restart=snapshot(DB)
changed_after_restart=[k for k in before if before[k]!=after_restart.get(k)]
# All domain records must be unchanged; account startup should preserve the same values.
assert not changed_after_restart,changed_after_restart
assert DB.stat().st_ino==manifest['original_database']['inode'],'Database file must not be replaced'
assert DB.stat().st_uid==manifest['original_database']['uid']
assert oct(DB.stat().st_mode&0o777)==manifest['original_database']['mode']
proc=Path('/proc')/str(new['pid'])
env=dict(x.split('=',1) for x in (proc/'environ').read_bytes().decode().split('\0') if '=' in x)
assert env['LABEL_STUDIO_HOST']=='http://127.0.0.1:8081'
diff=[k for k in original['environment'] if original['environment'][k]!=env.get(k) and k not in {'TMUX','TMUX_PANE'}]
assert diff==['LABEL_STUDIO_HOST'],diff
assert (proc/'cmdline').read_bytes().decode().split('\0')[:-1]==original['args']
log('all tables identical after restart; exact argv and preserved environment verified')
base='http://127.0.0.1:8080';browser='http://127.0.0.1:8081'
headers={'Host':'127.0.0.1:8081'}
credentials=json.loads((RUN/'private/credentials.json').read_text())
key=credentials['api_key']
assert '.' not in key,'Use supported refresh flow separately for non-legacy tokens'
token_headers={**headers,'Authorization':'Token '+key}
api_status={}
for path in ['/api/current-user/whoami','/api/projects?page_size=10','/api/projects/6','/api/tasks?project=6&page_size=100']:
 r=requests.get(base+path,headers=token_headers,timeout=30)
 api_status[path]=r.status_code
 assert r.status_code==200,(path,r.status_code)
log('token-authenticated whoami, project list, Project 6 and task APIs HTTP 200')
class Inputs(HTMLParser):
 def __init__(self):super().__init__();self.fields={}
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='input' and a.get('name'):self.fields[a['name']]=a.get('value','')
session=requests.Session();session.headers.update(headers)
page=session.get(base+'/user/login/',timeout=30)
form=Inputs();form.feed(page.text)
csrf=form.fields['csrfmiddlewaretoken']
r=session.post(base+'/user/login/?next=/projects/6/data/',data={'email':credentials['username'],'password':credentials['password'],
 'csrfmiddlewaretoken':csrf,'persist_session':'on'},headers={'Origin':browser,'Referer':browser+'/user/login/'},allow_redirects=False,timeout=30)
assert r.status_code==302,('normal_login_failed',r.status_code)
cookie_status={}
for path in ['/api/current-user/whoami','/api/projects?page_size=10','/projects/6/data/']:
 r=session.get(base+path,allow_redirects=False,timeout=30)
 cookie_status[path]=r.status_code
 assert r.status_code==200,(path,r.status_code)
 if path=='/projects/6/data/':html=r.text
public_host=re.search(r'\bhostname:\s*"([^"]*)"',html).group(1)
assert public_host==browser
assert 'http://127.0.0.1:8080' not in html,'old absolute localhost port remains in Project 6 HTML'
asset_urls=re.findall(r'(?:src|href)="(http://127\.0\.0\.1:\d+/[^" ]+)"',html)
assert all(urlparse(u).port==8081 for u in asset_urls)
js=requests.get(base+'/react-app/main.js',headers=headers,timeout=30).text
assert 'gateway:`${window.APP_SETTINGS.hostname}/api`' in js
# Verify source image HTTP bytes under a real session; no task or annotation mutations.
tasks=session.get(base+'/api/tasks?project=6&page_size=100',timeout=30).json()
rows=tasks['tasks'] if isinstance(tasks,dict) else tasks
assert len(rows)==20
image_checks=[]
for t in rows:
 image=session.get(base+t['data']['image'],timeout=30)
 assert image.status_code==200
 gid=t['data']['group_id'];obs=json.loads((ROOT/'data/canonical/observations'/(gid+'.json')).read_text())
 assert hashlib.sha256(image.content).hexdigest()==obs['source']['image_sha256']
 image_checks.append(t['id'])
log('normal session login with CSRF passed; UI host is 8081; all 20 original screenshots match')
after=snapshot(DB)
changed=[k for k in before if before[k]!=after.get(k)]
# Normal authenticated requests update login/activity timestamps; no research/auth identity changes allowed.
allowed={'htx_user'}
assert set(changed)<=allowed,changed
old=sqlite3.connect(Path(manifest['backup']).as_uri()+'?mode=ro',uri=True)
now=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True)
user_columns=[r[1] for r in old.execute('PRAGMA table_info(htx_user)')]
if 'htx_user' in changed:
 a=old.execute('SELECT * FROM htx_user ORDER BY id').fetchall();b=now.execute('SELECT * FROM htx_user ORDER BY id').fetchall();assert len(a)==len(b)
 changed_fields=sorted({k for x,y in zip(a,b) for k,v,w in zip(user_columns,x,y) if v!=w})
 assert set(changed_fields)<={'last_login','last_activity'},changed_fields
else:changed_fields=[]
projects=now.execute('SELECT id,title FROM project ORDER BY id').fetchall()
counts=[{'id':pid,'name':name,'tasks':now.execute('SELECT count(*) FROM task WHERE project_id=?',(pid,)).fetchone()[0],
 'annotations':now.execute('SELECT count(*) FROM task_completion WHERE project_id=?',(pid,)).fetchone()[0]} for pid,name in projects]
old.close();now.close()
for file,name in [('experiments/remote_a100/runtime/review/state/label-studio/.env','label-studio.env'),('experiments/remote_a100/runtime/review/state/credentials.json','credentials.json')]:
 assert (ROOT/file).read_bytes()==(RUN/'private'/name).read_bytes()
result={'at':datetime.now(timezone.utc).isoformat(),'old_pid':original['pid'],'new_pid':new['pid'],'listener':'127.0.0.1:8080',
 'browser_origin':public_host,'changed_application_environment_keys':diff,'token_api_status':api_status,'cookie_session_status':cookie_status,
 'csrf_protected_login_http':302,'frontend_api_base':public_host+'/api','old_port_in_project_html':False,'assets_all_use_8081':True,
 'screenshot_tasks_verified':image_checks,'sqlite_integrity':'ok','database_inode_preserved':True,'database_permissions_preserved':True,
 'database_tables_identical_immediately_after_restart':True,'normal_login_changed_user_fields':changed_fields,'projects':counts,
 'all_other_database_tables_unchanged':True,'auth_credentials_and_secret_file_unchanged':True,
 'actual_Mac_browser_verified':False,'Mac_PID_52214':'No Mac commands executed; remote session cannot inspect this PID on Mac',
 'VS_Code_forward':'User-reported local 8081 -> remote 8080; forwarding configuration not changed or directly inspected',
 'validation_transport':'Remote HTTP requests with Host/Origin/Referer matching the forwarded browser origin; real token and session authentication'}
(RUN/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
(RUN/'database_table_hashes.json').write_text(json.dumps({'before':before,'after_restart':after_restart,'after_validation':after},indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
