"""Read-only metadata inventory; annotation contents are never exported."""
import csv,datetime,json,logging,pathlib,sqlite3
O=pathlib.Path(__file__).resolve().parent;ROOT=O.parents[5]
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
c=sqlite3.connect('file:'+str(ROOT/'experiments/remote_a100/runtime/review/state/label-studio/label_studio.sqlite3')+'?mode=ro',uri=True)
rows=[]
for pid,title,created,updated in c.execute('select id,title,created_at,updated_at from project order by id').fetchall():
 tasks,task_last=c.execute('select count(*),max(updated_at) from task where project_id=?',(pid,)).fetchone()
 submitted,annotated=c.execute('select count(*),count(distinct task_id) from task_completion where project_id=? and was_cancelled=0',(pid,)).fetchone()
 ann_last=c.execute('select max(updated_at) from task_completion where project_id=?',(pid,)).fetchone()[0]
 cancelled=c.execute('select count(*) from task_completion where project_id=? and was_cancelled=1',(pid,)).fetchone()[0]
 drafts,draft_last=c.execute('select count(*),max(updated_at) from tasks_annotationdraft where task_id in (select id from task where project_id=?)',(pid,)).fetchone()
 predictions=c.execute('select count(*) from prediction where project_id=?',(pid,)).fetchone()[0]
 if pid in (12,14):status='active';reason='Recent partial review with drafts' if pid==12 else 'Newly authorized Stage 4 human review'
 elif pid in (8,9,10,11):status='dormant/paused';reason='Unfinished drafts or unreviewed queue; no activity in last 7 days'
 else:status='historical/frozen';reason='Completed earlier pilot/test fixture' if pid!=4 else 'Read-only source reference collection'
 assessment='Preserve; no archive/delete requested'
 if pid in (2,3,13):assessment='Candidate for archival as a retained test fixture; deletion safety not established: contains a submitted annotation, and downstream dependencies/backup restorability have not been verified. Do not delete.'
 if pid==13:assessment+=' Project 13 is explicitly referenced as excluded synthetic evidence in stage4/counterfactual_data_design.md and acl2027_research_proposal.md; retain its audit provenance.'
 if pid in (2,3):assessment+=' The synthetic_demo workflow is documented in scripts/verify_local_e2e.py; retain reproducibility fixtures.'
 rows.append({'project_id':pid,'title':title,'task_count':tasks,'submitted_annotations':submitted,'tasks_with_submitted_annotations':annotated,'draft_count':drafts,'cancelled_annotations':cancelled,'prediction_count':predictions,'last_activity_utc':max(x for x in [created,updated,task_last,ann_last,draft_last] if x),'classification':status,'classification_basis':reason,'archive_delete_assessment':assessment})
 logging.info('Inventoried project %s: %s tasks, %s submitted annotations, %s drafts',pid,tasks,submitted,drafts)
c.close()
report={'as_of_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':'Persistent Label Studio SQLite database opened with mode=ro','classification_note':'Advisory assessment, not a server archive/freeze state. Historical/frozen identifies retained completed pilots and test/reference fixtures; dormant/paused identifies unfinished queues inactive >7 days; active includes recent partial review and newly authorized Stage 4. No state changed.','last_activity_definition':'Maximum project creation/update, task update, annotation update (including cancelled), and draft update; not a browser access/login audit.','count_definition':'Submitted annotations excludes cancelled; multiple annotations can belong to one task. Drafts counted separately.','projects':rows}
(O/'project_inventory.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
with (O/'project_inventory.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
logging.info('Saved complete read-only inventory of %s projects',len(rows))
