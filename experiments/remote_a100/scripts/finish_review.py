"""Freeze only after all human decisions exist; make a new approved-only export run.
This command never launches inference, training, downloads, or GPU processes.
"""
import argparse,json,os
from pathlib import Path
from datetime import datetime,timezone
from androidcontrol_annotation.io import Config,unique_dir,write_json
from androidcontrol_annotation.pilot_review import finish_pilot_review
from androidcontrol_annotation.workflow import load_checkpoint
from dataset import audit_and_prepare
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--config',type=Path,required=True)
p.add_argument('--session',type=Path,required=True)
a=p.parse_args()
if not os.environ.get('TMUX') and not os.environ.get('SLURM_JOB_ID'):
    p.error('Run inside remote tmux or an approved scheduler')
print(datetime.now(timezone.utc).isoformat(),'checking every human review decision',flush=True)
cfg=Config(a.config)
receipt=finish_pilot_review(cfg,a.session)
load_checkpoint(cfg,receipt['checkpoint'])
root=Path(__file__).resolve().parents[1]
out=unique_dir(root,'review-completed')
write_json(out/'human_review_receipt.json',receipt,immutable=True)
print(datetime.now(timezone.utc).isoformat(),'canonical human-review checkpoint verified',receipt['checkpoint'],flush=True)
groups,summary=audit_and_prepare(cfg,out)
write_json(out/'dataset_eligibility_summary.json',summary,immutable=True)
print(json.dumps({'run':str(out),'approved_groups':len(groups),'inference_started':False,'training_started':False}),flush=True)
