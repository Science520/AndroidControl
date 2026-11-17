import datetime,json,math,os,sqlite3,xml.etree.ElementTree as ET
from collections import Counter
from prepare import *
from reconcile import validate
observations={
68:'Where2Go bottom navigation item is a stylized spelling of Where to Go. Both submitted boxes identify it; use58 only by explicit user choice.',
69:'Madagascar Palm is the top plant row, visually distinct from Abyssinian Banana. Box covers the plant row including checkbox; no claim that its whole extent is clickable.',
70:'Three-dot menu at the right of Office Work recording; distinct from Recording_3 and the toolbar menu.',
71:'Black Add button at bottom right; distinct from Select size at bottom left.',
72:'Top-left Printed denim jacket product card and name match the instruction; distinct from neighboring Denim jacket. Card contains a heart subcontrol; broad visual extent does not establish equivalent actions throughout.',
73:'General text row below Settings; distinct from Events from Gmail.',
74:'Hamburger icon at upper left; distinct from the month dropdown arrow and other toolbar icons.',
75:'Green Save button at bottom of plant-selection screen.',
76:'No expanded search field visible. Rectangle encloses toolbar magnifying-glass icon. Literal search bar correspondence unresolved; explicit user needs_context decision retained.',
77:'Wildlife category chip; distinct from Beach, Food, Relaxation and Hills & Mountains.',
78:'Bottom-right Lenovo IdeaPad Flex5 14ALC05 product card; Flex5 distinguishes it from other IdeaPad5 items. Original instruction spelling LenovoIdealPad preserved. Card includes heart subcontrol; no full-card action claim.',
79:'Foreground DELETE confirmation button; distinct from CANCEL and dimmed background controls.',
80:'Top-right shopping bag icon with badge1; distinct from heart below and Add button at bottom.',
81:'Delete row in foreground Office Work.m4a menu; distinct from Rename, Set as and Open with.',
82:'Standalone plus button at lower right of Blossom screen; distinct from composite light/plus icon on plant card.',
83:'Green Directions button in Aravali Biodiversity Park bottom card; distinct from location and layers icons.',
84:'App search icon in upper-right toolbar; distinct from keyboard search key.',
85:'Traveller Stories tab near top; distinct from Discover Places and search field.',
86:'Bicycle travel-mode option with 3hr28 duration; distinct from walking, motorbike, transit and car.',
87:'Show week number toggle aligned with its label; distinct from Show declined events and other settings toggles.'}
log('1/5 revalidate explicit reconciliation and all original geometry/provenance')
tasks=json.loads((O/'checkpoint/native_tasks.json').read_text());plan=json.loads((O/'checkpoint/reconciliation.json').read_text());assert sha(O/'checkpoint/native_tasks.json')==plan['native_export_sha256'];manifest=json.loads((P/'candidate_manifest.json').read_text());expected={e['example_id']:e for e in manifest['examples']};projected,result=validate(tasks,plan,manifest)
geometry=[]
for t in tasks:
 for kind,items in [('submission',t['annotations']),('draft',t['drafts'])]:
  for a in items:
   for key in ['created_at','updated_at']:datetime.datetime.fromisoformat(a[key].replace('Z','+00:00'))
   r=box(a);v=r['value'];assert [r['original_width'],r['original_height']]==[1080,2400];assert r.get('image_rotation',0)==v.get('rotation',0)==0
   assert all(type(v[k]) in [int,float] and math.isfinite(v[k]) for k in ['x','y','width','height']);assert 0<=v['x']<v['x']+v['width']<=100 and 0<=v['y']<v['y']+v['height']<=100
   geometry.append({'task_id':t['id'],'kind':kind,'id':a['id'],'original_rectangle':r,'geometry_valid':True,'timestamps_valid':True})
assert len(geometry)==22;save('geometry_checks.json',geometry)
# Projection retains source timestamps but corrections have distinct provenance in this envelope.
canonical=[]
for t,r,op in zip(projected,result['records'],plan['operations']):
 e=expected[r['example_id']]
 assert e['episode_id'] not in manifest['excluded_pilot_episode_ids']+manifest['excluded_previous_dev_episode_ids'];assert e['duplicate_cluster_id'] not in manifest['excluded_duplicate_cluster_ids']
 canonical.append({'task_id':t['id'],'source_annotation_id':op['source_annotation_id'],'annotation':r,'interaction_testability':'not_testable','visual_identification_status':'ambiguous' if t['id']==76 else 'visually_identified','reconciliation':{'version':plan['version'],'recorded_at':plan['recorded_at'],'source_result_sha256':op['source_result_sha256'],'changes':op['changes'],'authority':op['authority'],'submitted_at_semantics':'annotation.submitted_at is the original source submission timestamp; metadata corrections were authorized in conversation, not resubmitted in Label Studio.'},'source':e,'visual_audit':observations[t['id']]})
save('checkpoint/canonical_development.json',{'schema_version':'canonical-development-reconciled-v1','project_id':8,'inference_authorized':False,'records':canonical});save('checkpoint/validation.json',result)
log('2/5 apply heading-only Project8 form clarification, preserve native records and other projects')
con=sqlite3.connect(f'file:{RT}/state/label-studio/label_studio.sqlite3?mode=ro',uri=True);before=json.loads((O/'database_before.json').read_text());assert fingerprints(con)==before
s=connect();live=get(s,'/api/projects/8/');assert live['label_config']==json.loads((O/'checkpoint/project_before.json').read_text())['label_config']
cfg=(O/'label_config.xml').read_text();ET.fromstring(cfg)
r=s.patch('http://127.0.0.1:8080/api/projects/8/',json={'label_config':cfg},timeout=60);r.raise_for_status();after_project=get(s,'/api/projects/8/');assert after_project['label_config']==cfg;save('checkpoint/project_after.json',after_project)
after=fingerprints(con);assert after==before
save('preservation_verification.json',{'before':before,'after':after,'native_tasks_annotations_drafts_predictions_and_other_projects_unchanged':True,'backup_sha256':sha(O/'private/before.sqlite3'),'form_only_change':True,'browser_interaction_tested':False,'form_note':'No dependency preventing not_assessed found in XML. Added field headings only; could not reproduce reported browser interaction failure.'})
for p,h in json.loads((O/'historical_preservation.json').read_text()).items():assert sha(ROOT/p)==h,p
log('3/5 create complete visual-only QA report and immutable canonical manifest')
rows=[]
for c in canonical:
 t=c['task_id'];r=c['annotation'];e=c['source'];b=', '.join(f'{v:.3f}' for v in r['visual_target_region'])
 rows.append(f"| {t} / {c['source_annotation_id']} | {e['instruction'].replace('|','&#124;')} | {b} | {r['decision']} | {r['contrast']} | {observations[t]} |")
approved=[c for c in canonical if c['annotation']['decision']=='approved'];eps=Counter(c['source']['episode_id'] for c in approved);apps=Counter(c['source']['application_package'] for c in approved);contrasts=Counter(c['annotation']['contrast'] for c in approved)
coverage={'all_tasks':20,'native_annotations':21,'native_drafts':1,'approved':19,'needs_context':[76],'episodes':dict(eps),'applications':dict(apps),'contrasts':dict(contrasts),'exact_duplicate_images':20-len({c['source']['image_sha256'] for c in canonical}),'repeated_episodes':{e:n for e,n in eps.items() if n>1},'functional_coverage':{'not_assessed':20},'verified_functional_regions':0,'interaction_evidence_records':0,'coverage_gate_passed':result['coverage_gate_passed'],'inference_authorized':False};save('coverage.json',coverage)
report='''# Project8 annotation QA reconciliation

Observed result: 20 final reconciled records; 19 retain human approval and Task76 is needs_context by explicit user instruction. Task68 uses annotation58 by explicit user choice of the newer submission. No automatic latest-version policy is used. All 20 final functional_coverage values are not_assessed, all interaction_testability values are not_testable, and all verified_action_region and interaction_evidence arrays are empty. Nineteen visual identities are supported; Task76 is ambiguous against the literal instruction. Its blue rectangle remains present and unchanged.

## Authority, history and canonical use

The user personally reviewed all screenshots for visual identification and explicitly authorized metadata correction, newer Task68 selection and Task76 needs_context. The adapter does not create a new human submission or forge its identity/timestamp. Reconciliation time and assistant execution are recorded separately from the original reviewer and submission times. The 19 existing approvals are inherited; the only decision change is the user-directed needs_context.

A full online SQLite backup precedes changes (private/before.sqlite3). All 20 tasks, annotation IDs57–77, and draft106 remain unchanged in the live database and are preserved in checkpoint/native_tasks.json. This includes both57 and58. No native annotation is overwritten or deleted. The canonical result is checkpoint/canonical_development.json plus hash-bound checkpoint/reconciliation.json, not an unqualified Label Studio export. Historical entries in Label Studio therefore still display partial/approved; these are historical values, not the final reconciled metadata. Future scoring must use this canonical checkpoint, and exclude Task76. The derived single-source projection exists only for schema validation; it is not imported into Label Studio and does not delete drafts.

## Validation and limitations

All20 image hashes, exact instruction hashes (including spelling and trailing spaces), served-image hashes, source observation hashes and raw record hashes match the frozen candidate manifest. Each screenshot is1080x2400. All21 submitted rectangles and draft106 are finite, positive, nonrotated and in bounds. All original annotation timestamps parse and source reviewer ID1 (annotator@localhost.local) is retained. Source submission timestamps span2026-11-15T10:48:56.820312Z–2026-11-15T13:31:38.349259Z. No required final fields are missing. No blue geometry or instruction was edited; no repair, rounding or clamping was used in canonical conversion. Pixel values below are rounded for display only.

Source screenshots were visually inspected with exact instructions and annotation positions; the semantic findings below are observations, not inferred clickability. Some visual boxes cover rows/cards including secondary subcontrols (69,72,78). These remain approved visual extents, not verified functional regions. Missing app interaction evidence is appropriate for this visual-only scope and is never counted as functional success. No accessibility parent-child relationship is treated as interaction evidence. Old Tasks58 and62 remain unresolved for their previously disputed exact interactions.

There are no byte-identical screenshots. Related screens repeat within episodes; these are not independent samples. Coverage and uncertainty must use episode grouping. Exclusion against the frozen pilot/old-development episode and exact-image cluster lists passes; this does not certify exhaustive perceptual near-duplicate absence. Nine apps and two contrast categories do not establish broad GUI diversity. App identity inherits source package provenance; installed application versions are not verified.

## Task68 comparison

[Side-by-side original screenshots, rectangles, notes and timestamps](review/task68_comparison.html). [Full original version content](review/task68_original_versions.json).

Annotation57: created10:48:56.820312Z, updated10:48:56.820333Z. Annotation58: created11:17:20.039962Z, updated11:17:20.039976Z. Draft106: created10:54:03.783800Z, updated10:54:03.783814Z, attached to57 (all dates2026-11-15 UTC). Draft result equals57 exactly. Compared with57,58 changes the blue box, result IDs and status from visually_identified to visually_identified + not_testable; notes, approval, contrast and partial value agree. No boxes are averaged or expanded. The explicitly selected58 geometry is copied exactly into the final record;57 and draft106 are preserved.

## Task76 context

[Original screenshot, rectangle and source details](review/task76_context.html). Exact instruction: "click on the search bar". Source: episode457, AJIO, example ac-8befccd654afc44ad200aa83; exact step, source paths and hashes are in review/task76_source.json. The image shows a magnifying-glass toolbar icon, not an expanded search field. No rewrite or source correction is justified. User decision: needs_context. Retain rectangle, exclude from approved validation until independently clarified in a new version.

## All20 visual audits

| Task / source annotation | Exact instruction | Visual rectangle x1,y1,x2,y2 (pixels) | Final decision | Human contrast | Observed target and distinction |
|---|---|---|---|---|---|
'''+ '\n'.join(rows)+'''

## Coverage and gate

19 approved,9 episodes,9 applications;16 object and3 attribute examples. Maximum3 examples per episode. The pre-registered coverage gate passes (at least18 approvals,8 episodes,7 apps, maximum3 per episode, two contrast categories with at least2 each). Functional coverage is0 verified cases; functional evaluation is unavailable, not0% accuracy and not success. The 20-candidate source pool still falls5 short of the earlier target25; excluding76 leaves19 eligible examples.

## Form clarification and tests

Project8 alone received additional explanatory headings. Machine control names, allowed values and selection modes are unchanged. Visually_identified and not_testable remain independent checkbox selections; functional_coverage is a separate single-choice control containing not_assessed. No XML dependency blocking that value was found. The reported browser interaction issue was not reproduced; browser behavior is not certified fixed. Ten reconciliation/form tests pass, including rejection of altered geometry, deleted draft, changed reviewer, missing task, earlier68 selection, automatic76 approval and unverified functional claim. The existing frozen v1.1 validator validates the authorized projection without modifying its source.

## Next stage

This checkpoint resolves the metadata QA blockers for screenshot-grounded evaluation. It is not a protocol-performance result or authorization to run inference. No inference, training, model download, pilot release or GPU/process modification occurred. Wait for explicit next-stage authorization. Previous diagnostic/adjudication/QA reports and the7/10 historical result are unchanged. A later interaction study needs exact-version evidence before any functional region may be added, in a new version.
'''
(O/'annotation_qa_report.md').write_text(report)
(O/'RECONCILIATION_PROTOCOL.md').write_text('''# Human reconciliation v1

This versioned sidecar is the explicit resolution of a schema that otherwise requires exactly one submission and no pending draft. It preserves the native export and binds each selected annotation and draft to SHA256, then applies only the user-authorized metadata changes. It does not alter the grounding prompt, parser, geometry, scoring, coverage thresholds, original schema or historical reports.

Authorized map: Task68 submission58; Tasks69–87 sole submission. For all20 set functional_coverage=not_assessed. For19 supported targets set region_status=[visually_identified,not_testable]; for76 set region_status=[not_testable], canonical visual_identification_status=ambiguous and decision=needs_context. Other decisions and contrasts remain inherited. All blue region objects are byte-equivalent under canonical JSON comparison to the selected source; no green regions or evidence are added. Original notes are preserved, even where superseded by the explicit Task76 decision.

Validate with reconcile.py. It rejects unknown task populations, source-hash changes, draft changes, unauthorized overrides and false functional claims. test_reconcile.py supplies adversarial checks before application. The frozen v1.1 schema validates the derived final annotation. The envelope carries canonical interaction_testability and reconciliation provenance without adding fields to the frozen schema. annotation.submitted_at denotes the original human source timestamp, not the later metadata correction.

Canonical freeze includes all20 records and original21 submissions plus draft. Only19 approved records are eligible for future visual evaluation. Native Label Studio values are historical; do not silently prefer the latest annotation or score a plain native export. No inference authorization is supplied by this record.
''')
files=[{'path':str(f.relative_to(O/'checkpoint')),'sha256':sha(f)} for f in sorted((O/'checkpoint').iterdir()) if f.is_file()]
cp={'kind':'immutable-canonical-development-human-reconciled-v1','created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files':files,'reconciliation_code_sha256':sha(O/'reconcile.py'),'candidate_manifest_sha256':sha(P/'candidate_manifest.json'),'prior_annotation_schema_sha256':sha(F/'clickable_region_schema.json'),'inference_authorized':False,'approved':19,'needs_context':[76]};cp['checkpoint_id']=digest(cp);save('checkpoint/checkpoint_manifest.json',cp)
for f in (O/'checkpoint').iterdir():os.chmod(f,0o400)
log('4/5 append project tracker and freeze artifact manifest')
with (ROOT/'PROJECT.md').open('a') as f:f.write(f'\n## 2026-11-15 16: reconciliation of Project8 visual-only annotations\n- **What changed / was done:** Created versioned user-authorized reconciliation without altering any21 native submissions, draft106, task data or blue rectangles. Task68 selects58 explicitly; Task76 needs_context; all20 final functional_coverage values not_assessed. Added explanatory Project8 form headings only.\n- **Files:** experiments/remote_a100/{O.name}/ (report, comparison, immutable checkpoint, adapter, tests, backup and preservation checks).\n- **Result:**19 approved across9 episodes/9 apps,16 object/3 attribute; coverage passes,0 verified action regions.10 tests passed. Canonical checkpoint `{cp["checkpoint_id"]}`. Native Label Studio values remain historical; use canonical_development.json. No inference/training or GPU changes; explicit next-stage authorization required.\n')
save('artifact_manifest.json',{'created_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'checkpoint_id':cp['checkpoint_id'],'files':[{'path':str(f.relative_to(O)),'sha256':sha(f)} for f in sorted(O.rglob('*')) if f.is_file() and f.name!='artifact_manifest.json' and not f.name.endswith(('.log','.exit')) and '__pycache__' not in f.parts]})
log('5/5 complete '+json.dumps({'checkpoint_id':cp['checkpoint_id'],**coverage}))
