"""Read-only v1.1 adapter; preserves native submissions, supports legacy single choices."""
import copy,importlib.util,json,sys
from pathlib import Path
import jsonschema
O=Path(__file__).resolve().parent;P=O.parent/'prospective-grounding-20261114T153500Z'
spec=importlib.util.spec_from_file_location('frozen_review_v1',P/'validate_review.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
SCHEMA=json.loads((O/'clickable_region_schema.json').read_text())
def normalize_task(task):
 t=copy.deepcopy(task)
 if len(t.get('annotations',[]))!=1:return t,None
 entries=[r for r in t['annotations'][0]['result'] if r['from_name']=='region_status']
 legacy.require(len(entries)==1,'one region_status control required')
 choices=entries[0]['value']['choices'];allowed={'visually_identified','interaction_verified','ambiguous','not_testable'}
 legacy.require(bool(choices) and len(choices)==len(set(choices)) and set(choices)<=allowed,'invalid status choices')
 action=[v for v in choices if v!='visually_identified']
 legacy.require(len(action)<=1,'select only one action status alongside visually_identified')
 entries[0]['value']['choices']=[action[0] if action else 'visually_identified']
 return t,list(choices)
def convert_task(task,expected,evidence_root=P):
 t,choices=normalize_task(task);record=legacy.convert_task(t,expected,evidence_root)
 record.update(schema_version='visual-action-regions-v1.1',recorded_region_status=choices,visual_identification_status='visually_identified' if 'visually_identified' in choices else 'not_recorded')
 jsonschema.Draft202012Validator(SCHEMA).validate(record)
 return record
def validate_export(tasks,manifest):
 normalized=[normalize_task(t)[0] for t in tasks]
 summary=legacy.validate_export(normalized,manifest)
 expected={r['example_id']:r for r in manifest['examples']}
 summary['records']=[convert_task(t,expected[t['data']['example_id']]) for t in tasks]
 summary['annotation_adapter']='v1.1 independent visual/action checkboxes; original annotations unchanged'
 return summary
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('Usage: validate_review.py full_export.json')
 try:print(json.dumps(validate_export(json.loads(Path(sys.argv[1]).read_text()),json.loads((P/'candidate_manifest.json').read_text())),indent=2))
 except Exception as e:
  print(json.dumps({'review_structure_valid':False,'inference_authorized':False,'error':str(e)}));raise SystemExit(1)
