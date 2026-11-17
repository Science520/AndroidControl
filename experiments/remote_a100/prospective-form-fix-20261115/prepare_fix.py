from pathlib import Path
import json
O=Path(__file__).resolve().parent;P=O.parent/'prospective-grounding-20261114T153500Z'
s=(P/'human_review/label_config.xml').read_text()
s=s.replace('Region status describes evidence certainty; ambiguous action extent can coexist with a clear visual target.','Select visually_identified if you can identify the blue target. ALSO select not_testable if you cannot test its behavior. These are independent checkboxes. Without interaction evidence, leave green regions empty and choose functional_coverage = not_assessed.')
s=s.replace('<Choices name="region_status" toName="image" choice="single"','<Choices name="region_status" toName="image" choice="multiple"')
(O/'label_config.xml').write_text(s)
schema=json.loads((P/'clickable_region_schema.json').read_text())
schema['title']='Visual/action regions v1.1: independent visual identification and action testability'
schema['properties']['schema_version']={'const':'visual-action-regions-v1.1'}
schema['required']+=['visual_identification_status','recorded_region_status']
schema['properties']['visual_identification_status']={'enum':['visually_identified','not_recorded'],'description':'Explicit human selection only. Legacy approvals without this selection are not silently rewritten.'}
schema['properties']['recorded_region_status']={'type':'array','uniqueItems':True,'minItems':1,'maxItems':2,'items':{'enum':['visually_identified','interaction_verified','ambiguous','not_testable']}}
schema['description']='Append-only amendment. region_status retains the normalized legacy action status for scoring compatibility; visual_identification_status and recorded_region_status retain the independent human choices. At most one action-status checkbox may be selected along with visually_identified. Same boxes, evidence and scoring rules.'
(O/'clickable_region_schema.json').write_text(json.dumps(schema,indent=2)+'\n')
print('Prepared additive checkbox amendment; original files unchanged',flush=True)
