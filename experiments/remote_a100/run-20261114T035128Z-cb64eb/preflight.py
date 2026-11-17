import os,sys,json,sqlite3,shutil
from pathlib import Path
from collections import Counter
from androidcontrol_annotation.io import Config,read_json,read_jsonl,write_json,digest,file_hash,now
from androidcontrol_annotation.pilot_review import load_session,resolution_records,saved_annotation,fingerprint
from androidcontrol_annotation.annotations import select_annotation,choice,text,content_hash,check_content
from androidcontrol_annotation.source_reconciliation import validate_review,content_fields
from androidcontrol_annotation.service import native_tasks
from androidcontrol_annotation.workflow import load_checkpoint,verify_task,user_id
out=Path(__file__).resolve().parent
cfg=Config('experiments/remote_a100/runtime/review/config.yaml')
sp=Path('experiments/remote_a100/runtime/review/state/pilot_reviews/source-reconciliation-20261113T160734.536019Z-d549a4')
def save(name,value): write_json(out/name,value,immutable=True)
def log(s): print(now(),s,flush=True)
log('Stage 1: preserve live SQLite with consistent backup API')
db=cfg.state_root/'label-studio/label_studio.sqlite3'; dst=out/'private/label_studio.sqlite3.backup'
st=db.stat(); before=file_hash(db)
with sqlite3.connect(db.as_uri()+'?mode=ro',uri=True) as source, sqlite3.connect(dst) as target:
    source.backup(target)
    integrity=target.execute('PRAGMA integrity_check').fetchall()
os.chmod(dst,st.st_mode & 0o777); shutil.copystat(db,dst)
assert integrity==[('ok',)],integrity
save('database_backup.json',{'source':str(db),'source_size':st.st_size,'source_sha256_before_backup':before,'backup':str(dst),'backup_sha256':file_hash(dst),'integrity':integrity})
for name in ['projects.json','revisions.json','latest_checkpoint.json']:
    if (cfg.state_root/name).exists(): shutil.copy2(cfg.state_root/name,out/'private'/name)
for name in ['progress.json','session.json','final_checkpoint.json']:
    if (sp/name).exists(): shutil.copy2(sp/name,out/'private'/name)
log('Stage 2: read native Projects 1, 5, 6; preserve submissions')
projects={str(i):native_tasks(cfg,i) for i in [1,5,6]}; save('private/project_snapshots.json',projects)
for pid,tasks in projects.items(): log(f'Project {pid}: {len(tasks)} tasks, {sum(len(t.get("annotations",[])) for t in tasks)} annotations, {sum(len(t.get("drafts",[])) for t in tasks)} drafts')
_,session=load_session(sp); progress=read_json(sp/'progress.json')
log('Stage 3: verify frozen checkpoint, source artifacts, session and resolution proofs')
cp,meta=load_checkpoint(cfg,progress['review_checkpoint']); save('frozen_checkpoint_verified.json',{'path':str(cp),'id':meta['checkpoint_id']})
bundle=resolution_records(cfg,sp)
save('source_version_differences.json',[{'source_task_id':t['id'],'historical_fingerprint':bundle['records'][t['data']['group_id']]['historical_fingerprint'],'current_fingerprint':fingerprint(t),'changed':fingerprint(t)!=bundle['records'][t['data']['group_id']]['historical_fingerprint']} for t in projects['1']])
originals={t['data']['group_id']:t for t in session['original_tasks']}
candidates={c['group_id']:c for c in read_jsonl(cfg.canonical/'candidates.jsonl')}
links=next(v for v in cfg.state()['reviews'].values() if v['project_id']==6)['tasks']
rows=[]; complete=True
log('Stage 4: verify every submitted decision and immutable binding')
for task in sorted(projects['6'],key=lambda t:originals[t['data']['group_id']]['id']):
    gid=task['data']['group_id']; original=originals[gid]; proof=bundle['records'][gid]; link=links[gid]
    row={'original_task_id':original['id'],'review_task_id':task['id'],'group_id':gid,'errors':[]}
    try: a=select_annotation(task)
    except ValueError as e:
        complete=False; row['errors'].append(str(e)); rows.append(row); continue
    r=a['result']; row['annotation_id']=a['id']; row['reviewer_id']=user_id(a); row['original_annotator_id']=user_id(saved_annotation(original))
    for field in ['review_type','review_decision','source_version_decision','proposal_disposition']:
        try: row[field]=choice(r,field)
        except ValueError as e: row['errors'].append(str(e))
    for label,fn in [
      ('source_version',lambda:validate_review(original,proof,a)),
      ('source_binding',lambda:verify_task(cfg,original,candidates[gid])),
      ('review_binding',lambda:verify_task(cfg,task,candidates[gid],review=True)),
      ('proposal_response',lambda:text(r,'proposal_response'))]:
        try: fn()
        except ValueError as e: row['errors'].append(label+': '+str(e))
    if row.get('review_type')!='self_review': row['errors'].append('Pilot requires self_review')
    if row.get('review_decision') not in {'approved','rejected','needs_review','needs_context'}: row['errors'].append('Missing human review decision')
    if row.get('proposal_disposition') not in {'accept','modify','reject','no_proposal_checked'}: row['errors'].append('Missing proposal disposition')
    row['source_content_hash']=content_hash(saved_annotation(original)['result'],original['data']['source_binding_hash'])
    row['review_content_hash']=content_hash(r,original['data']['source_binding_hash'])
    row['review_data_hash']=digest(task['data']); row['resolution_proof_hash']=digest(proof)
    assert row['review_data_hash']==link['review_data_hash']
    assert row['resolution_proof_hash']==link['resolution_proof_hash']
    assert row['source_content_hash']==link['source_revision_hash']
    assert saved_annotation(original)['id']==link['source_annotation_id']
    for key in ['checkpoint_id','source_annotation_id','source_revision_hash']: assert task['data'][key]==link[key]
    obs=verify_task(cfg,task,candidates[gid],review=True)
    image=cfg.data_root/obs['source']['image_relpath']
    row['screenshot_sha256']=file_hash(image); assert row['screenshot_sha256']==obs['source']['image_sha256']
    try:
        check_content(obs,candidates[gid],r,language=choice(r,'language')); row['content_validation']='pass'
    except ValueError as e: row['content_validation']=str(e)
    if row.get('source_version_decision')=='use_current_source':
        expected=content_fields(saved_annotation(original)['result']); actual=content_fields(r)
        row['version_mismatch_fields']=[k for k in expected.keys()|actual.keys() if expected.get(k)!=actual.get(k)]
    rows.append(row)
    log(f"Original {original['id']} / review {task['id']}: {row.get('review_decision')}; errors={row['errors']}; content={row['content_validation']}")
summary={'created_at':now(),'submitted_complete':complete and len(rows)==20,'review_counts':dict(Counter(r.get('review_decision','missing') for r in rows)),'tasks':rows,'all_review_checks_pass':all(not r['errors'] for r in rows)}
save('review_preflight.json',summary)
log('Stage 4 complete: '+json.dumps({k:v for k,v in summary.items() if k!='tasks'}))
if not summary['submitted_complete']: raise SystemExit(2)
