"""Budgeted v5 lease state machine. The outer driver owns the lock and status."""
from v2 import *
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
    return n+(7 if (d/'batch7.json').exists() else 0)
def completed():
    return sum(finished(x.parent) for x in P.glob('*-*/launch.json'))
def checkpoint(phase,evidence,diagnosis,change,nxt,tests='frozen tests and recorded verification'):
    record=dict(utc=now(),phase=phase,evidence=evidence,diagnosis=diagnosis,change=change,tests=tests,
        next=nxt,requested=budget_used(),completed=completed(),manifest=digest(P/'go.json'))
    with (F/'DECISIONS.jsonl').open('a') as h:h.write(dump(record)+'\n');h.flush();os.fsync(h.fileno())
    put(F/'CHECKPOINT.md',f"""# AndroidControl v2 · {phase}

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
def guard():
    token=read(P/'go.json')
    m=F/token['manifest']
    assert digest(m)==token['digest']
    for f,h in read(m).items():assert digest(ROOT/f)==h,f
    assert all(not (J/z).exists() for z in ('B3','B9'))
    assert read(P/'initial.json')['supervisor_unchanged']
    assert (P/'initial.done').read_text().strip()=='passed'
    assert read(P/'heartbeat_check.json')['times'][2]>read(P/'heartbeat_check.json')['times'][0]
    assert read(F/'tests.json')['pass']
    check_old()
def cost(ph):
    return 1500 if ph in DEV else 3400 if ph=='V' else 2000 if not nine(ph) else 5700
def check(ph):
    budget(budget_used(),count(ph),read(P/'control/start.json')['deadline_unix'],cost(ph),(P/'STOP_AFTER_PHASE').exists())
    permit(ph)
    assert check_health()==(True,0)
def cpu(ph,script,tag,*args):
    executable=PY9 if nine(ph) else PY
    command([executable,'-Bu',F/script,ph,*args],tag,cpu_env(nine(ph)))
def bind_phase(ph):
    if not (F/f'{ph}_tokens.json').exists():
        cpu(ph,'prepare.py',P/f'{ph}_prepare.log')
    tok=read(F/f'{ph}_tokens.json')
    assert tok['binding']==digest(P/f'{ph}.bound') and tok['mask']==digest(P/f'{ph}.mask') and tok['system']==sha(system(ph))
    return tok
def launch(ph,k,st):
    guard();check(ph)
    name=f'{ph}-{k}';d=attempt_dir(ph,k)
    st.pulse(phase='prepare '+name)
    tok=bind_phase(ph)
    assert jobs(ph,k)==read(P/f'{name}.spec')
    check(ph)
    d.mkdir(mode=0o700,exist_ok=False)
    pre(d,'before')
    check(ph)
    duration=cost(ph)
    relative=Path('experiments/gui_factory/leases')/('fmt2-'+name+'-'+uuid.uuid4().hex[:12])
    put(d/'lease',str(relative)+'\n',True)
    before=completed()
    plan=dict(phase=ph,attempt=k,requested=count(ph),utc=now(),projected_s=duration,
        spec=digest(P/f'{name}.spec'),worker=digest(F/'decode.py'),tokens=tok,manifest=digest(P/'go.json'))
    put(d/'launch.json',plan,True)
    put(d/'wrapper.log','v5 lease '+str(relative)+'\n',True)
    with st.mu:
        st.base=before;st.path=ROOT/relative
        st.pulse(phase=name,cleanup_verified=False,rows_done=before,rows_planned=budget_used())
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
        st.pulse(cleanup_verified=True,rows_done=completed(),rows_planned=budget_used())
    return ok
def mark(ph,k):
    d=attempt_dir(ph,k)
    assert finished(d)==count(ph)
    assert read(d/'audit.json')['success'] and read(d/'audit.json')['verified']
    files=[d/x for x in ['audit.json','evidence.json','launch.json','v5.exit']]+list(d.glob('[0-9]*.jsonl'))
    if ph in DEV:files.append(d/'batch7.json')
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
        if ph=='V' or k==2:raise RuntimeError('failed technical job '+ph)
def score(ph,st):
    d=proof(ph);k=read(d/'launch.json')['attempt']
    st.pulse(phase='offline review '+ph)
    if not (d/'replay.json').exists():
        cpu(ph,'replay.py',d/'replay.log',str(k))
    data=read(d/'replay.json')
    assert digest(d/'metrics.json')==data['metrics']
    if ph in DEV or ph=='V':
        put(F/f'{ph}_result.json',dict(**data,proof=digest(P/f'{ph}.verified'),replay=digest(d/'replay.json')),True)
        v=decision(ph)
        checkpoint(ph,'Development decision '+str(v['pass'])+' with digest '+digest(F/f'{ph}_result.json'),
            'Fixed accuracy, validity and memory requirements. Failed checks '+str([a for a,b in v['checks'].items() if not b]),
            'No repairs or outcome filtering.','Freeze the first pass, or advance only under the ordered rule.')
        return v['pass']
def interfaces(st):
    for ph in DEV:
        phase(ph,st)
        if score(ph,st):
            w=dict(phase=ph,digest=digest(F/f'{ph}_result.json'),system=sha(system(ph)))
            put(F/'winner.json',w,True)
            phase('V',st)
            ok=score('V',st)
            break
    else:ok=False;w=None
    g=dict(winner=w,V=digest(F/'V_result.json') if w else None,
        attempts={p:digest(F/f'{p}_result.json') for p in DEV if (F/f'{p}_result.json').exists()},
        original=digest(ARCH/'gate_dev.json'),manifest=digest(P/'go.json'))
    g['pass']=ok
    if (F/'gate_dev_v2.json').exists():
        g['utc']=read(F/'gate_dev_v2.json')['utc']
    else:g['utc']=now()
    put(F/'gate_dev_v2.json',g,True)
    put(F/'gate_dev_v2_digest.json',dict(sha256=digest(F/'gate_dev_v2.json')),True)
    return ok
def run(st):
    from analysis_v2 import analyze
    from deliver import finish
    state='DONE';reason='All authorized branches finished.'
    try:
        guard();pre(P,'live')
        for x in ('dev','A'):
            assert read(ARCH/f'gate_{x}.json')['pass']==(x=='A')
        st.pulse(state='RUNNING',phase='prepared',cleanup_verified=True,detach_ready=True,rows_done=completed(),rows_planned=budget_used())
        checkpoint('ready','Rebuilt 4,750 pairs. Archived A and both EOS checks reproduced.','History-field overlap may be associated with invalid outputs.','Freeze and test two key substitutions.','C3, then development without reading C outcomes.')
        phase('C3',st)
        passed=interfaces(st)
        score('C3',st);analyze('C3')
        if passed:
            budget(budget_used(),28000,st.data['deadline_unix'],cost('B3')+cost('B9'),(P/'STOP_AFTER_PHASE').exists())
            for ph in ('B3','B9'):phase(ph,st)
            for ph in ('B3','B9'):score(ph,st)
            analyze('B')
            phase('C9',st);score('C9',st);analyze('C9')
        else:reason='9B interface gate failed. B and C9 skipped.'
    except Drain as e:
        state='STOPPED';reason=str(e)
    except Exception as e:
        traceback.print_exc()
        state='NEEDS_CODE';reason=f'Inspect the last phase {st.data["phase"]} and failure in private/flow.log ({type(e).__name__}). Resume from verified receipts.'
    if st.path:
        st.pulse(state='RECOVERY_REQUIRED',detach_ready=False)
        d=next(p.parent for p in P.glob('*-*/lease') if ROOT/p.read_text().strip()==st.path)
        drain(d,st)
    if (P/'C3.verified').exists() and not (F/'C3_results.json').exists() and state=='STOPPED':
        score('C3',st);analyze('C3')
    st.pulse(phase='closing audit',detach_ready=False)
    for f in P.glob('*-*/lease'):
        command([REVIEW,'-Bu',MAN,'verify',ROOT/f.read_text().strip()],f.parent/'end.json')
        z=read(f.parent/'end.json');assert z['verified'] and not z['outstanding_suspensions'] and not z['anomalies']
    pre(P,'final')
    checkpoint(state,reason,'Only prespecified branches and whole attempts.','No further generation in this turn of the controller.', 'Review report and audit.' if state=='DONE' else reason)
    finish(state,reason)
    st.pulse(state=state,phase='signed off' if state=='DONE' else reason,rows_done=completed(),rows_planned=budget_used(),cleanup_verified=True)
    log('closed',state,reason)
