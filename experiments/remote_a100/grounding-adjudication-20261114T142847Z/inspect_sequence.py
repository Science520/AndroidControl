import json,sys,datetime
from pathlib import Path
O=Path(__file__).resolve().parent;R=O.parents[2];sys.path.insert(0,str(R/'src'))
from androidcontrol_annotation.sources import decode
from androidcontrol_annotation.prepare import parse_tree
print(datetime.datetime.now(datetime.timezone.utc).isoformat(),'Inspect Task 58 next observation',flush=True)
o=json.loads((O/'source_evidence/task-58-observation.json').read_text());ep=json.loads((R/'data'/o['source_reference']['context_reference']['episode_manifest']).read_text());f,_=decode((R/'data'/ep['raw_record_path']).read_bytes());k=o['source']['step_index']
(O/'source_evidence/task-58-next-screenshot.png').write_bytes(f['screenshots'][k+1])
(O/'task58_source_sequence.json').write_text(json.dumps({'step':k,'action':json.loads(f['actions'][k]),'next_instruction':f['step_instructions'][k+1].decode() if k+1<len(f['step_instructions']) else None,'next_tree':parse_tree(f['accessibility_trees'][k+1],'1018',k+1)},indent=2)+'\n')
print('Saved recorded action, next screenshot and tree; no interaction replay',flush=True)
