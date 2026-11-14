"""Synthetic-only regression tests for explicit remote source reconciliation."""
import copy
import pytest
from test_pilot_review import pilot_runtime, submit_resolutions, control
from androidcontrol_annotation import pilot_review as pilot, source_reconciliation as reconcile, workflow
from androidcontrol_annotation.io import IntegrityError, read_json
from androidcontrol_annotation.exporter import collect


def setup(pilot_runtime):
    cfg,projects,cp,proposals=pilot_runtime
    old=pilot.prepare_draft_review(cfg,cp,proposals)
    submit_resolutions(projects,old)
    originals=copy.deepcopy(projects[1])
    # Current source changed since the original frozen checkpoint.
    projects[1][0]['annotations'][0]['result'].append(control('notes','SYNTHETIC new current source note'))
    projects[1][0]['annotations'][0]['updated_at']='2026-01-04T00:00:00Z'
    projects[1][0]['drafts']=[]
    return cfg,projects,old,originals


def test_explicit_versions_are_preserved_and_not_approval(pilot_runtime):
    cfg,projects,old,originals=setup(pilot_runtime)
    with pytest.raises(IntegrityError,match='Project 1 task'):
        pilot.advance_pilot_review(cfg,old['session'])
    before=copy.deepcopy(projects)
    new=reconcile.prepare(cfg,old['session'])
    assert reconcile.prepare(cfg,old['session'])==new
    bundle=pilot.resolution_records(cfg,new)
    proof=bundle['records'][projects[1][0]['data']['group_id']]
    assert proof['historical_task']==originals[0]
    assert proof['historical_resolution']['source_fingerprint']==pilot.fingerprint(originals[0])
    assert proof['source_fingerprint']==pilot.fingerprint(projects[1][0])
    advanced=pilot.advance_pilot_review(cfg,new)
    assert advanced['total']==4
    assert pilot.advance_pilot_review(cfg,new)['created']==0
    for pid,tasks in before.items(): assert projects[pid]==tasks
    assert collect(cfg,workflow.checkpoint(cfg))[0]==[]
    assert 'source_version_decision' in reconcile.form()
    for t in projects[advanced['project_id']]:
        assert not t['annotations']
        assert 'Frozen source fingerprint' in t['data']['comparison_html']
        assert not any(r['from_name'] in {'review_decision','review_type','source_version_decision'} for r in t['predictions'][0]['result'])
    with pytest.raises(ValueError,match='unannotated'): pilot.finish_pilot_review(cfg,new)
    forged=copy.deepcopy(proof); forged['result']=[]
    with pytest.raises(IntegrityError,match='proof mismatch'): pilot.validated_proof(projects[1][0],forged)
    projects[1][0]['annotations'][0]['updated_at']='2026-02-01T00:00:00Z'
    with pytest.raises(IntegrityError,match='Project 1 changed'): pilot.resolution_records(cfg,new)


def test_changed_project5_cannot_reuse_reconciliation(pilot_runtime):
    cfg,projects,old,originals=setup(pilot_runtime)
    new=reconcile.prepare(cfg,old['session'])
    projects[old['project_id']][0]['annotations'][0]['updated_at']='2026-02-01T00:00:00Z'
    with pytest.raises(IntegrityError,match='Project 5 resolution changed'): pilot.resolution_records(cfg,new)


def test_collector_requires_version_selection_and_rejection_evidence(pilot_runtime):
    cfg,projects,old,originals=setup(pilot_runtime)
    rejected=projects[1][1]
    next(r for r in rejected['annotations'][0]['result'] if r['from_name']=='status')['value']['choices']=['rejected']
    new=reconcile.prepare(cfg,old['session']); advanced=pilot.advance_pilot_review(cfg,new)
    t=next(t for t in projects[advanced['project_id']] if t['data']['group_id']==rejected['data']['group_id'])
    result=copy.deepcopy(t['predictions'][0]['result'])
    result += [control('review_type','self_review'),control('review_decision','approved'),control('proposal_disposition','modify'),control('proposal_response','SYNTHETIC explicit fixture review')]
    t['annotations']=[{'id':90001,'result':result,'completed_by':7,'created_at':'2026-02-01T00:00:00Z','updated_at':'2026-02-01T00:00:00Z','last_action':'submitted'}]
    assert collect(cfg,workflow.checkpoint(cfg))[0]==[]
    result.append(control('source_version_decision','manual_reconciliation'))
    assert collect(cfg,workflow.checkpoint(cfg))[0]==[]  # Prior rejection persists.
    result += [control('rejection_override','change_rejection_based_on_new_evidence'),
               {'from_name':'rejection_evidence','to_name':'screen','type':'textarea','value':{'text':['SYNTHETIC ONLY new evidence']}}]
    assert len(collect(cfg,workflow.checkpoint(cfg))[0])==1
    next(r for r in result if r['from_name']=='source_version_decision')['value']['choices']=['use_current_source']
    assert collect(cfg,workflow.checkpoint(cfg))[0]==[]  # Baseline selection must match exact content/status.
    next(r for r in result if r['from_name']=='source_version_decision')['value']['choices']=['manual_reconciliation']
    t['annotations'][0]['completed_by']=8
    assert collect(cfg,workflow.checkpoint(cfg))[0]==[]


def test_display_only_relative_age_does_not_change_immutable_lineage(pilot_runtime):
    cfg,projects,old,originals=setup(pilot_runtime)
    new=reconcile.prepare(cfg,old['session'])
    before=pilot.resolution_records(cfg,new)
    projects[old['project_id']][0]['annotations'][0]['created_ago']='SYNTHETIC 20 minutes ago'
    assert pilot.resolution_records(cfg,new)==before
    assert reconcile.prepare(cfg,old['session'])==new
    projects[old['project_id']][0]['annotations'][0]['updated_at']='2026-03-01T00:00:00Z'
    with pytest.raises(IntegrityError,match='Project 5 resolution changed'):
        pilot.resolution_records(cfg,new)
