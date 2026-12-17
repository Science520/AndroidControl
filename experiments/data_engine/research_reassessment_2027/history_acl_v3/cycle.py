"""Budgeted v5 lease state machine. The outer driver owns the lock and status."""
from protocol3 import *
from schedule import check_alloc
from lease_review import command,pre,restored
from driver import check_health
import traceback
class Drain(Exception):pass
def budget(total,n,deadline,seconds,stop):
    if stop:raise Drain('STOP_AFTER_PHASE')
    if total+n>60000:raise Drain('generation ceiling')
    if time.time()+seconds+300>=deadline:raise Drain('deadline projection')
def budget_used():
    return sum(read(x)['requested'] for x in P.glob('*-*/launch.json'))
def finished(d):
    n=0
    for p in d.glob('[0-9]*.jsonl'):
        with p.open('rb') as fp:n+=sum(line.endswith(b'\n') for line in fp)
    return n+(6*len(list(d.glob('*.fixture'))))
def completed():
    return sum(finished(x.parent) for x in P.glob('*-*/launch.json'))
def checkpoint(phase,evidence,diagnosis,change,nxt,tests='frozen tests and recorded verification'):
    record=dict(utc=now(),phase=phase,evidence=evidence,diagnosis=diagnosis,change=change,tests=tests,
        next=nxt,requested=budget_used(),completed=completed(),manifest=digest(P/('locked.json' if (P/'locked.json').exists() else 'go.json')))
    with (F/'DECISIONS.jsonl').open('a') as h:h.write(dump(record)+'\n');h.flush();os.fsync(h.fileno())
    put(F/'CHECKPOINT.md',f"""# AndroidControl v3 · {phase}

{record['utc']} UTC

{evidence}

{diagnosis}

{change}

{tests}

Requested {record['requested']} of 60,000 generations. Stored {record['completed']} including fixtures.

Manifest SHA-256 `{record['manifest']}`

Next step — {nxt}

Check `private/status.json` and the private flow log first. From the repository root use `bash {F.relative_to(ROOT)}/start.sh` only for a drained, verified resumable phase before the fixed deadline. An existing owner is never replaced.
""")
    log('checkpoint',phase,record['requested'],record['completed'],nxt)
def guard(ph):
    token=read(P/('go.json' if ph in ('P1','P2') else 'locked.json'))
    m=F/token['manifest']
    assert digest(m)==token['digest']
    for f,h in read(m)["files"].items():assert digest(ROOT/f)==h,f
    assert all(not (J/z).exists() for z in ('B3','B9'))
    assert read(P/'initial.json')['supervisor_unchanged']
    assert (P/'archive.ok').exists() and (P/'more.ok').exists()
    assert read(P/'heartbeat_check.json')['times'][2]>read(P/'heartbeat_check.json')['times'][0]
    assert read(F/'tests.json')['pass']
    check_old()
def cost(ph):return 600 if ph in PROBES else 1200
def check(ph):
    check_alloc()
    budget(budget_used(),count(ph),read(P/'control/start.json')['deadline_unix'],cost(ph)+2700,(P/'STOP_AFTER_PHASE').exists())
    permit(ph)
    assert check_health()==(True,0)
def bind_phase(ph):
    c=cohort(ph)
    t=read(F/f'{c}_tokens.json')
    assert t['binding']==digest(P/f'{c}.bound') and t['mask']==digest(P/f'{c}.mask') and t['system']==sha(system(ph))
    return t
def launch(ph,k,st):
    guard(ph);check(ph)
    name=f'{ph}-{k}';d=attempt_dir(ph,k)
    st.pulse(phase='prepare '+name)
    tok=bind_phase(ph)
    assert jobs(ph,k)==read(P/f'{name}.spec')
    check(ph)
    d.mkdir(mode=0o700,exist_ok=False)
    pre(d,'before')
    check(ph)
    duration=cost(ph)
    relative=Path('experiments/gui_factory/leases')/('acl3-'+name+'-'+uuid.uuid4().hex[:12])
    put(d/'lease',str(relative)+'\n',True)
    before=completed()
    plan=dict(phase=ph,attempt=k,requested=count(ph),utc=now(),projected_s=duration,
        spec=digest(P/f'{name}.spec'),worker=digest(F/'decode.py'),tokens=tok,manifest=digest(P/('locked.json' if (P/'locked.json').exists() else 'go.json')))
    put(d/'launch.json',plan,True)
    put(d/'wrapper.log','v5 lease '+str(relative)+'\n',True)
    with st.mu:
        st.base=before;st.path=ROOT/relative
        st.pulse(phase=name,cleanup_verified=False,rows_done=before,rows_planned=budget_used(),charged_sequences=budget_used())
    log('launch v5',name,count(ph))
    with (d/'controller.log').open('xb') as f:
        rc=subprocess.run([REVIEW,'-Bu',MAN,'run','--directory',relative,P/f'{name}.spec'],env=maskenv(nine(ph)),stdout=f,stderr=subprocess.STDOUT).returncode
    put(d/'v5.exit',rc,True)
    st.pulse(phase='verify '+name)
    return drain(d,st)
def drain(d,st):
    ok=restored(d)
    with st.mu:
        st.path=None
        st.pulse(cleanup_verified=True,rows_done=completed(),rows_planned=budget_used(),charged_sequences=budget_used())
    return ok
def mark(ph,k):
    d=attempt_dir(ph,k)
    assert finished(d)==count(ph)
    assert read(d/'audit.json')['success'] and read(d/'audit.json')['verified']
    files=[d/x for x in ['audit.json','evidence.json','launch.json','v5.exit']]+list(d.glob('[0-9]*.jsonl'))
    if ph in PROBES:files.extend(d.glob('*.fixture'))
    put(P/f'{ph}.verified',dict(attempt=k,hashes={f.name:digest(f) for f in files}),True)
    return proof(ph)
def resume_case(has_launch,has_receipt,ok,k):
    if not has_launch:return 'launch'
    if not has_receipt:return 'recover'
    if ok:return 'reuse'
    return 'retry' if k==1 else 'block'
def phase(ph,st):
    if (P/f'{ph}.verified').exists():return proof(ph)
    for k in (1,2):
        d=attempt_dir(ph,k)
        if k==2 and not (d/'launch.json').exists():
            assert (P/'technical_retry.json').exists() and not list(P.glob('*-2/launch.json'))
        audit=d/'audit.json'
        action=resume_case((d/'launch.json').exists(),audit.exists(),audit.exists() and read(audit)['success'],k)
        if action=='launch':
            if d.exists():
                assert not (d/'lease').exists()
                d.rename(P/('precheck_'+ph+'_'+uuid.uuid4().hex[:8]))
            ok=launch(ph,k,st)
        elif action=='recover':
            assert (d/'v5.exit').exists() and (d/'lease').exists()
            ok=drain(d,st)
        else:ok=action=='reuse'
        if ok:
            out=mark(ph,k)
            checkpoint(d.name,'All jobs exited successfully. Restoration verified. Evidence SHA-256 '+digest(d/'audit.json'),
                'Only complete restored records can enter the comparison.','Seal this attempt and preserve the raw suffixes.','Apply the fixed branch rules.')
            return out
        checkpoint(d.name,'Technical failure, lease restored. '+digest(audit),'Check runtime failure independently of outcome.','Preserve failed rows and charge the full requested attempt.','One clean retry if allowed and affordable.')
        if ph in ('P1','P2') or k==2 or len(list(P.glob('*-2/launch.json'))):raise RuntimeError('failed technical job '+ph)
        assert read(audit)['verified'] and not read(audit)['success'] and not (d/'score.log').exists()
        assert (P/'technical_retry.json').exists() and read(P/'technical_retry.json')['phase']==ph
def stop_check():
    if (P/'STOP_AFTER_PHASE').exists():raise Drain('STOP_AFTER_PHASE')
    if time.time()>read(P/'control/start.json')['deadline_unix']-240:raise Drain('deadline')
def waitreview(st,file,q):
    checkpoint('review',q,'All current leases verified and closed.','No new lease before the next plan.',q)
    st.pulse(state='REVIEW_READY',phase=q,detach_ready=False)
    while not file.exists():
        stop_check();time.sleep(3)
    stop_check()
    assert check_health()==(True,0)
    st.pulse(state='RUNNING',phase='continue',detach_ready=False)
def run(st):
    state='NEEDS_CODE';reason='check private logs'
    try:
        guard('P1');pre(P,'live')
        st.pulse(state='RUNNING',phase='prepared',cleanup_verified=True,rows_done=completed(),rows_planned=budget_used(),charged_sequences=budget_used())
        from inference import teacher_review
        for ph in ('P1','P2'):
            if ph=='P2':
                waitreview(st,P/'review1.json','How does P1 change the second falsification test?')
                if not read(P/'review1.json')['proceed']:break
                assert read(P/'review1.json')['digest']==digest(F/'P2.md')
            phase(ph,st)
            stop_check()
            teacher_review(ph)
        waitreview(st,P/'locked.json','Which single conditional contrast survives the two pilots and negative control?')
        frozen=read(F/read(P/'locked.json')['manifest'])
        order=frozen['phases']
        assert order in (['E','M','O','G'],['E','O','G'])
        guard('E')
        st.pulse(state='RUNNING',phase='frozen',detach_ready=True)
        # Complete all frozen generation first. Scores never control a subsequent lease.
        for ph in order:
            stop_check()
            phase(ph,st)
        for ph in order:
            stop_check();st.pulse(phase='CPU '+ph)
            d=proof(ph)
            if ph in PROBES:teacher_review(ph)
            else:command([PY,'-Bu',F/'score_generated.py',ph],d/'score.log',cpu_env(False))
        command([sys.executable,'-Bu',F/'analysis3.py','all'],P/'analysis.log')
        pre(P,'research_end')
        waitreview(st,P/'writing.json','What survives the independent replication and control tests? Revise the paper and check the ledger.')
        state='DONE';reason='Completed and reviewed'
    except Drain as e:
        state='STOPPED';reason=str(e)
    except BaseException as e:
        traceback.print_exc()
        state='NEEDS_CODE';reason=f'Inspect {st.data["phase"]} in private/flow.log ({type(e).__name__}).'
    if st.path:
        st.pulse(state='RECOVERY_REQUIRED',detach_ready=False)
        d=next(p.parent for p in P.glob('*-*/lease') if ROOT/p.read_text().strip()==st.path)
        drain(d,st)
    st.pulse(phase='closing audit',detach_ready=False,cleanup_verified=False)
    for f in P.glob('*-*/lease'):
        command([REVIEW,'-Bu',MAN,'verify',ROOT/f.read_text().strip()],f.parent/'end.json')
        z=read(f.parent/'end.json');assert z['verified'] and not z['outstanding_suspensions'] and not z['anomalies']
    pre(P,'final')
    st.pulse(cleanup_verified=True)
    if state=='DONE':
        command([sys.executable,'-Bu',F/'finalize.py'],P/'signoff.log')
        assert read(F/'final.json')['complete']
    else:put(F/'partial.md','# '+state+'\n\n'+reason+'\n\nCharged '+str(budget_used())+'. Stored '+str(completed())+'. Verified restoration. See CHECKPOINT.md and private logs.\n')
    checkpoint(state,reason,'No outstanding leases.','Preserve complete attempts.', 'Read REPORT.md.' if state=='DONE' else reason)
    st.pulse(state=state,phase='signed off' if state=='DONE' else reason,rows_done=completed(),rows_planned=budget_used(),charged_sequences=budget_used(),cleanup_verified=True)
    log('closed',state,reason)
