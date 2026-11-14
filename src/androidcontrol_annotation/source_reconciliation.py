"""Explicit source-version lineage for the remote pilot; no human decisions generated."""
from __future__ import annotations
import copy
from pathlib import Path
from xml.etree import ElementTree as ET
from .annotations import choice, content_hash, text
from .io import IntegrityError, digest, now, read_json, unique_dir, write_json
from . import pilot_review as pilot

FORMAT = 'pilot-source-reconciliation-v2'
PROOF = 'explicit-source-versions-v1'
CONTROLS = {'source_version_decision', 'rejection_override', 'rejection_evidence'}


def content_fields(result):
    # Status is part of an exact baseline selection. Review workflow fields are not.
    excluded = CONTROLS | {'review_decision','review_type','proposal_disposition','proposal_response'}
    return pilot.result_fields([r for r in result if r.get('from_name') not in excluded])


def source_proof(current, historical, old_proof=None):
    if current['id'] != historical['id'] or current['data'] != historical['data']:
        raise IntegrityError('Source identity/image binding changed; cannot reconcile')
    if old_proof:
        pilot.validated_proof(historical, old_proof)
        result=old_proof['result']
    else:
        # A new unresolved native draft must not be silently discarded.
        from .annotations import select_annotation
        result=select_annotation(current)['result']
    return {'format':PROOF,'source_task_id':current['id'],'source_fingerprint':pilot.fingerprint(current),
            'historical_task':copy.deepcopy(historical),'historical_fingerprint':pilot.fingerprint(historical),
            'historical_resolution':copy.deepcopy(old_proof),'result':copy.deepcopy(result),
            'result_hash':digest(pilot.result_fields(result)),
            'current_source_content_hash':content_hash(pilot.saved_annotation(current)['result'],current['data']['source_binding_hash'])}


def validate_proof(current, proof):
    old=proof['historical_task']
    expected=source_proof(current,old,proof['historical_resolution'])
    if proof != expected: raise IntegrityError('Explicit source-version proof mismatch')
    return pilot.saved_annotation(current)


def proof_identity(proof):
    """Ignore API display-only fields such as created_ago; preserve stored bytes."""
    return {**{k:v for k,v in proof.items() if k != "working_task"},
            "working_task_fingerprint":pilot.fingerprint(proof["working_task"])}


def records(cfg, session_path):
    out,session=pilot.load_session(session_path)
    old=session['historical_session']
    if old['session_id'] != digest({k:v for k,v in old.items() if k!='session_id'}):
        raise IntegrityError('Historical session seal mismatch')
    progress=read_json(out/'progress.json')
    live={t['id']:t for t in pilot.native_tasks(cfg,session['source_project_id'])}
    originals={t['id']:t for t in session['original_tasks']}
    if set(live)!=set(originals) or any(pilot.fingerprint(live[k])!=pilot.fingerprint(v) for k,v in originals.items()):
        raise IntegrityError('Project 1 changed after explicit source-version snapshot; create another reconciliation session')
    working={t['id']:t for t in pilot.native_tasks(cfg,progress['project_id'])}
    historical={t['id']:t for t in old['original_tasks']}
    result={}
    for tid,current in originals.items():
        proof=None
        if tid in old['draft_task_ids']:
            link=progress['tasks'][str(tid)]
            proof=pilot.validate_resolution(historical[tid],working[link['task_id']],link['data_hash'])
            # Prevent new Project 5 edits from changing a reconciliation in progress.
            captured=session['historical_resolution_records'][str(tid)]
            if proof_identity(proof) != proof_identity(captured):
                raise IntegrityError('Project 5 resolution changed after explicit snapshot')
            proof=copy.deepcopy(captured)  # Keep immutable captured API evidence, including display metadata.
        result[current['data']['group_id']]=source_proof(current,historical[tid],proof)
    return {'session':session,'progress':{'project_id':progress['project_id'],'tasks':progress['tasks']},'records':result}


def prepare(cfg, old_session_path):
    old_path,old=pilot.load_session(old_session_path)
    if old.get('format') == FORMAT: raise ValueError('Expected the original frozen review session')
    old_progress=read_json(old_path/'progress.json')
    live={t['id']:t for t in pilot.native_tasks(cfg,old['source_project_id'])}
    historical={t['id']:t for t in old['original_tasks']}
    if set(live)!=set(historical): raise IntegrityError('Original pilot task set changed')
    working={t['id']:t for t in pilot.native_tasks(cfg,old_progress['project_id'])}
    proofs={}
    from .workflow import verify_task
    from .io import read_jsonl
    candidates={c['group_id']:c for c in read_jsonl(cfg.canonical/'candidates.jsonl')}
    for tid,current in live.items():
        verify_task(cfg,current,candidates[current['data']['group_id']])
        if current['data']!=historical[tid]['data']: raise IntegrityError('Original source reference changed')
    for tid in old['draft_task_ids']:
        link=old_progress['tasks'][str(tid)]
        proofs[str(tid)]=pilot.validate_resolution(historical[tid],working[link['task_id']],link['data_hash'])
    key=digest({'old_session':old['session_id'],'current':{k:pilot.fingerprint(v) for k,v in live.items()},'proofs':{k:proof_identity(v) for k,v in proofs.items()}})
    state=cfg.state()
    # Recover prior v2 sessions even if an earlier key included display metadata.
    for item in state.get('pilot_sessions',{}).values():
        existing_path,existing=pilot.load_session(item['path'])
        if existing.get('format') == FORMAT and existing['historical_session']['session_id']==old['session_id']:
            if {t['id']:pilot.fingerprint(t) for t in existing['original_tasks']} == {k:pilot.fingerprint(v) for k,v in live.items()} and {k:proof_identity(v) for k,v in existing['historical_resolution_records'].items()} == {k:proof_identity(v) for k,v in proofs.items()}:
                records(cfg,existing_path)
                return existing_path
    known=state.get('pilot_sessions',{}).get(key)
    if known:
        out,_=pilot.load_session(known['path']); records(cfg,out)
        return out
    session={'format':FORMAT,'created_at':now(),'source_project_id':old['source_project_id'],
             'original_tasks':list(live.values()),'historical_session':old,'historical_resolution_records':proofs,
             'draft_task_ids':old['draft_task_ids'],'proposals':old['proposals'],
             'policy':'Explicit version association only; no semantic merge, no approval. Human selects final content in self_review.'}
    session['session_id']=digest(session)
    out=unique_dir(cfg.state_root/'pilot_reviews','source-reconciliation')
    write_json(out/'session.json',session,immutable=True)
    write_json(out/'progress.json',{'project_id':old_progress['project_id'],'tasks':old_progress['tasks']},immutable=True)
    state.setdefault('pilot_sessions',{})[key]={'path':str(out),'session_id':session['session_id']}
    cfg.save_state(state)
    records(cfg,out)
    return out


def form():
    root=ET.fromstring(pilot.comparison_form())
    controls=ET.fromstring('''<View>
      <Header value="版本核对 / Source version reconciliation: original Project 1 and Project 5 remain unchanged."/>
      <Choices name="source_version_decision" toName="screen" choice="single-radio" required="true">
        <Choice value="use_current_source"/><Choice value="use_submitted_working_copy"/><Choice value="manual_reconciliation"/>
      </Choices>
      <Header value="选择原样采用的版本须与下方编辑内容完全一致；任何修改（含完成状态）选 manual_reconciliation。说明理由后提交。" size="5"/>
      <Header value="原始 rejected 任务保持拒绝；仅有新证据并明确改变决定时填写下面两项。" size="5"/>
      <Choices name="rejection_override" toName="screen" choice="single-radio"><Choice value="change_rejection_based_on_new_evidence"/></Choices>
      <TextArea name="rejection_evidence" toName="screen" editable="true" transcription="true" rows="2" maxSubmissions="1"/>
    </View>''')
    root.insert(1,controls)
    return ET.tostring(root,encoding='unicode')


def comparison(current,proof):
    old=proof['historical_task']; ann=pilot.saved_annotation(current); old_ann=pilot.saved_annotation(old)
    h='<h2>Explicit source-version reconciliation · NOT approval</h2>'
    h+='<p>Frozen source fingerprint: '+proof['historical_fingerprint']+'<br/>Current source fingerprint: '+proof['source_fingerprint']+'<br/>Submitted working content hash: '+proof['result_hash']+'</p>'
    h+=pilot._table(pilot.result_fields(old_ann['result']),pilot.result_fields(ann['result']),'Frozen original source','Current Project 1 source',only_changed=True)
    h+='<details><summary>All three versions (exact values)</summary>'
    h+=pilot._table(pilot.result_fields(old_ann['result']),pilot.result_fields(ann['result']),'Frozen original source','Current Project 1 source')
    h+=pilot._table(pilot.result_fields(ann['result']),pilot.result_fields(proof['result']),'Current Project 1 source','Submitted working copy / editable baseline')
    h+='</details><p>Prior draft-resolution submissions remain bound to the frozen source. The new self-review binds to the current source AND this immutable comparison. Choose the final version yourself.</p>'
    if choice(ann['result'],'status',False)=='rejected':
        h+='<p><strong>EXISTING REJECTION: preserve it unless you explicitly record new evidence and change your decision.</strong></p>'
    return h


def validate_review(current,proof,annotation):
    validate_proof(current,proof)
    from .workflow import user_id
    if user_id(annotation)!=user_id(pilot.saved_annotation(current)):
        raise ValueError('self_review must be submitted by the original annotator')
    result=annotation['result']
    decision=choice(result,'source_version_decision')
    if decision=='use_current_source': expected=pilot.saved_annotation(current)['result']
    elif decision=='use_submitted_working_copy':
        if proof['historical_resolution'] is None: raise ValueError('No submitted working copy for this group')
        expected=proof['result']
    elif decision=='manual_reconciliation': expected=result
    else: raise ValueError('Missing explicit source-version decision')
    if content_fields(result)!=content_fields(expected):
        raise ValueError('Selected source version differs from edited content; choose manual_reconciliation')
    text(result,'proposal_response')
    if choice(pilot.saved_annotation(current)['result'],'status',False)=='rejected' and choice(result,'review_decision')!='rejected':
        if choice(result,'rejection_override',False)!='change_rejection_based_on_new_evidence' or not text(result,'rejection_evidence',False):
            raise ValueError('Existing rejection requires explicit human change with new evidence')
