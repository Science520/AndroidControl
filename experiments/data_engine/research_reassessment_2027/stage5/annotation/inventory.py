from pathlib import Path
import sqlite3,json,hashlib,requests,sys,os
p=Path(__file__).resolve().parent
root=p.parents[4]
state=root/'experiments/remote_a100/runtime/review/state'
db=state/'label-studio/label_studio.sqlite3'
h=p.parents[1]/'stage4/human_review/opus_review_20261202'
c=sqlite3.connect(f'file:{db}?mode=ro',uri=True)
c.row_factory=sqlite3.Row
c.execute('begin')
sha=lambda b:hashlib.sha256(b).hexdigest()
f=h/'human_review_frozen.json'
assert sha(f.read_bytes())=='fa4fcb88a34d3cdb6743951daf1d69d93113a0b07cd0572e55089e47a9f9a32d'
for row in json.loads(f.read_text())['records']:
 for table,key in [('task','task'),('task_completion','annotation')]:
  assert dict(c.execute('select * from '+table+' where id=?',(row[key]['id'],)).fetchone())==row[key]
def snapshot(n):
 out={}
 for table, in c.execute("select name from sqlite_master where type='table' order by name"):
  cols=[x[1] for x in c.execute('pragma table_info("'+table+'")')]
  where='id' if table=='project' else 'project_id' if 'project_id' in cols else 'task_id' if 'task_id' in cols else None
  if where:
   cond=f'between 1 and {n}' if where!='task_id' else f'in (select id from task where project_id between 1 and {n})'
   rows=[tuple(r) for r in c.execute(f'select * from "{table}" where {where} {cond} order by rowid')]
   out[table]={'count':len(rows),'sha256':sha(json.dumps(rows,default=str,separators=(',',':')).encode())}
 return out
assert snapshot(13)==json.loads((h/'preservation_before.json').read_text())
before=p/'hashes_before.json'
if not before.exists():before.open('x').write(json.dumps(snapshot(14),indent=2))
assert json.loads(before.read_text())==snapshot(14)
c.close()
print('Historical hashes verified',db)
if sys.argv[-1]=='offline':sys.exit()
base='http://127.0.0.1:8080'
s=requests.Session();s.trust_env=False
s.get(base+'/health',timeout=10).raise_for_status()
key=json.loads((state/'credentials.json').read_text())['api_key']
s.headers['Authorization']='Bearer '+s.post(base+'/api/token/refresh',json={'refresh':key}).json()['access'] if key.count('.')==2 else 'Token '+key
def get(path):
 r=s.get(base+'/api/'+path,timeout=30);r.raise_for_status();return r.json()
if __name__=='__main__':
 projects=get('projects?page_size=100')
 assert len(projects['results'])==projects['count']
 rows=[(i['id'],i['title'],i['task_number']) for i in projects['results']]
 print(rows)
 assert set(range(1,15))<=set(i[0] for i in rows)
 tasks=get('tasks?project=14&page_size=100&fields=all')
 assert tasks['total']==len(tasks['tasks'])==24
 for t in tasks['tasks']:
  assert len(t['annotations'])==1 and not t['annotations'][0]['was_cancelled']
  assert any(t['id']==r['task']['id'] and t['annotations'][0]['id']==r['annotation']['id'] and t['annotations'][0]['result']==json.loads(r['annotation']['result']) for r in json.loads(f.read_text())['records'])
 print('24 live annotations identical')
