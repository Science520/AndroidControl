"""Create review tasks only; never submit annotations or decisions."""
import json
from pathlib import Path
from datetime import datetime, timezone
from androidcontrol_annotation.io import Config, read_json, write_json
from androidcontrol_annotation.service import native_tasks
from androidcontrol_annotation.pilot_review import fingerprint, advance_pilot_review, load_session
from androidcontrol_annotation.source_reconciliation import prepare
from androidcontrol_annotation.workflow import load_checkpoint
from dataset import audit_and_prepare

ROOT=Path(__file__).resolve().parents[3]
RUN=Path('/tmp/ac_remote_run_path').read_text().strip(); RUN=Path(RUN)
cfg=Config(ROOT/'experiments/remote_a100/runtime/review/config.yaml')
def log(s): print(datetime.now(timezone.utc).isoformat(),s,flush=True)
log('snapshot Projects 1 and 5 before creating review')
before={str(p):native_tasks(cfg,p) for p in (1,5)}
write_json(RUN/'evidence/projects_before_review.json',before,immutable=True)
original_session=cfg.state_root/'pilot_reviews/session-20261112T083006.558954Z-b93865'
log('validate four historical human resolutions and explicit current-source lineage')
new=prepare(cfg,original_session)
result=advance_pilot_review(cfg,new)
load_checkpoint(cfg,result['checkpoint'])
write_json(RUN/'review_project.json',result,immutable=True)
log('review project created: '+json.dumps(result,ensure_ascii=False))
after={str(p):native_tasks(cfg,p) for p in (1,5)}
assert {p:{t['id']:fingerprint(t) for t in ts} for p,ts in before.items()}=={p:{t['id']:fingerprint(t) for t in ts} for p,ts in after.items()}
review=native_tasks(cfg,result['project_id'])
assert len(review)==20 and all(not t['annotations'] for t in review)
write_json(RUN/'evidence/projects_after_review.json',after,immutable=True)
write_json(RUN/'evidence/review_tasks_initial.json',review,immutable=True)
log('verified 20 unsubmitted review tasks; original Projects 1 and 5 unchanged')
log('run existing approved collector and input-isolated dataset builder')
groups,summary=audit_and_prepare(cfg,RUN)
assert not groups
write_json(RUN/'dataset_eligibility_summary.json',summary,immutable=True)
log('approved-only dataset verified: '+str(len(groups))+' groups; human review pending')
