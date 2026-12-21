from common4 import *
P=Q
def jobs(ph,k):return read(Q/f'{ph}-{k}.spec')
from progress import tail
def check_health(workdir=None):
    w=tail(P/'witness.jsonl')
    ledger=read(MAN.parent/'private/allocations.json')
    healthy=bool(w.get('supervisor') and w.get('original') is False and w['age']<20 and time.time()-w['at']<5 and len(w['cards'])==4)
    uu=read(D0/'private/current.json')['gpus']
    for c in w['cards']:
        healthy &= bool(c['sup'] and c['ctx'] and c['st'] not in (None,'t','Z'))
        rec=ledger.get(uu[c['i']]['uuid'])
        if rec:
            healthy &= bool(workdir and Path(rec['directory']).resolve()==workdir.resolve() and rec['job']==c['job'] and rec['job'].startswith('acl8_') and c['contexts'] in (1,2))
        else:
            healthy &= not c['job'] and c['contexts']==1 and c['st']!='T' and c['u']>0
    return healthy,len({r['lease_id'] for r in ledger.values()})
from telemetry import inspect,records,longest
def command(args,target,env=None):
    log('run',Path(args[0]).name,Path(args[2]).name if len(args)>2 else '',target.name)
    with target.open('wb') as f: rc=subprocess.run(list(map(str,args)),env=env,stdout=f,stderr=subprocess.STDOUT).returncode
    put(target.with_name(target.name+'.exit'),rc)
    if rc:raise RuntimeError(f'{target.name} exit {rc}')
def pre(d,tag):
    assert not read(MAN.parent/'private/allocations.json')
    command([REVIEW,'-Bu',PRE],d/(tag+'.log'))
    command([sys.executable,'-Bu',W/'live_snapshot.py'],d/(tag+'.json'))
    h=read(d/(tag+'.json'))
    assert h['watch_uuid_match'] and h['no_remaining_leases'] and h['one_context_per_gpu'] and h['supervisor_unchanged'] and h['all_workers_supervised'] and not h['foreign']
    assert len(h['samples'])==3 and all(len(x['cards'])==4 and all(c['util_pct']>0 for c in x['cards']) for x in h['samples'])
    assert check_health()==(True,0)
def restored(d):
    l=ROOT/(d/'lease').read_text().strip()
    assert l.parent==ROOT/'experiments/gui_factory/leases' and l.name.startswith('acl8-')
    for i in range(90):
        if (l/'restoration_report.json').is_file() and not read(MAN.parent/'private/allocations.json'):break
        time.sleep(2)
    else:raise RuntimeError('watchdog recovery not yet verified')
    command([REVIEW,'-Bu',MAN,'verify',l],d/'verify.json')
    pre(d,'after')
    command([REVIEW,'-Bu',MAN,'verify',l],d/'fresh.json')
    m=read(l/'lease.json')
    assert digest(l/'lease.json')==(l/'lease.sha256').read_text().strip()
    assert m['backend']=='live' and m['version']==5 and m['controller_sha256']==digest(MAN)
    assert m['holder_parent']==read(D0/'private/supervisor.json')
    a=read(d/'launch.json')
    sp=jobs(a['phase'],a['attempt'])
    assert m['spec_sha256']==sha(json.dumps(sp,sort_keys=True)) and read(l/'spec.json')==sp
    report=read(l/'restoration_report.json')
    for r in [report,read(d/'verify.json'),read(d/'fresh.json')]:
        assert r['verified'] and not r['outstanding_suspensions'] and not r['anomalies']
    assert report['holder_parent_unchanged'] and not report['holder_relaunched'] and not report['duplicate_holder_parents']
    assert report['v3_inspect_passed'] and report['lease_id']==m['lease_id'] and report['holder_parent']==m['holder_parent']
    assert all(v['ok'] and not v['foreign'] and len(v['workers'])==4 for v in report['final_checks'])
    verifies=[read(p) for p in l.glob('verification-*.json')]
    assert len(verifies)>=2 and all(v['verified'] and v['strict_v3_check'] and v['check']['ok'] for v in verifies)
    intents=list(l.glob('gpu-*-intent-*.json'));recs=list(l.glob('gpu-*-resumed-*.json'))
    assert len(intents)==len(recs)==report['suspension_intents']==report['verified_resume_receipts']
    for f in intents:
        rec,=[read(p) for p in recs if read(p)['intent']==f.name]
        assert rec['verified'] and not rec['notes'] and rec['worker']==read(f)['worker']
        assert rec['proc_state'] not in ('T','t','Z',None) and min(rec['utilization_samples'][-2:])>=50
    used={j['gpu_index'] for j in sp['jobs']}
    assert len(used)==len(sp['jobs']) and used <= set(sp['allowed_gpu_indices'])
    assert set(report['gpus_ever_reserved']) <= used
    assert set(report['gpus_never_reserved'])==set(range(4))-set(report['gpus_ever_reserved'])
    if read(l/'result.json')['all_jobs_succeeded']:
        assert set(report['gpus_ever_reserved'])==used
    result=read(l/'result.json')
    assert result['restoration_verified'] and read(l/'released.json')['original_holder_workers_restored']
    ok=result['all_jobs_succeeded'] and not result['anomalies'] and read(d/'v5.exit')==0
    if ok:
        assert len(result['jobs'])==len(recs)==len(sp['jobs'])
        for job in result['jobs']:
            assert job['state']=='exited' and job['exit_code']==0 and not job['timed_out'] and not job['violation']
            assert job['gpu_uuid']==m['gpus'][job['gpu_index']]['uuid'] and job['peak_gpu_memory_mib']<=41505
    mon=inspect(d.name,True)
    check_history(list(records(Q/"witness.jsonl")))
    legacy=sum(1 for w in records(Q/'witness.jsonl') if datetime.datetime.fromisoformat(mon['start']).timestamp()<=w['at']<=datetime.datetime.fromisoformat(mon['last']).timestamp()+.01 and w['original'] is False)
    mon['combined_supervisor_faults']=mon['supervisor_faults']
    mon['displaced_standby_absent']=legacy
    mon['supervisor_faults']=mon['combined_supervisor_faults']-legacy
    assert mon['errors']==mon['supervisor_faults']==0 and mon['heartbeat_max_s']<=20
    for g in mon['gpus']:
        assert g['unreserved']==g['verified_running']
        assert not any(g[x] for x in ('witness_faults','unreserved_stopped','v5_identity_context_faults','foreign'))
        assert g['last_state'] in ('restored','holder_running')
    files=[l/f for f in ('lease.json','events.jsonl','result.json','released.json','spec.json','monitor.jsonl','restoration_report.json')]+intents+recs+list((l/'jobs').glob('*.log'))+[d/f for f in ('before.log','after.log','after.json','verify.json','fresh.json')]
    put(d/'evidence.json',{str(f.relative_to(ROOT)):digest(f) for f in files},True)
    mon.update(verified=True,receipts=len(recs),remaining=0,post_checks=3,success=bool(ok),evidence=digest(d/'evidence.json'),
        jobs=[{k:x[k] for k in ('gpu_index','name','started','ended','runtime_seconds','peak_gpu_memory_mib','exit_code')} for x in result['jobs']])
    put(d/'audit.json',mon,True)
    log('restoration verified',d.name,len(recs),mon['max_witness_gap'])
    return ok
def coverage():
    ws=list(records(P/'witness.jsonl'))
    check_history(ws)
    gaps=[b['at']-a['at'] for a,b in zip(ws,ws[1:])]
    alljobs=[];devices=[]
    for i in range(4):
        card=[dict(w['cards'][i],at=w['at']) for w in ws]
        idle=[z for z in card if not z['job']]
        assert all(z['sup'] and z['ctx'] and z['i']==i for z in card)
        assert all(z['st'] not in ('t','T','Z',None) and z['contexts']==1 for z in idle)
        uuid=read(D0/'private/current.json')['gpus'][i]['uuid'][:12]+'…'
        a=dict(gpu=i,uuid=uuid,samples=len(ws),unassigned=len(idle),unassigned_zero=sum(g['u']==0 for g in idle),idle_min=min(g['u'] for g in idle),
          assigned_zero=sum(bool(g['job']) and g['u']==0 for g in card),longest_zero=longest(g['u']==0 for g in card),receipts=0,monitor_ok=0,monitor_total=0)
        for path in sorted(P.glob('*-*/audit.json')):
            m=read(path);g=m['gpus'][i]
            assert g['uuid']==uuid and m['verified'] and digest(path.parent/'evidence.json')==m['evidence']
            if i==0:assert all(digest(ROOT/f)==v for f,v in read(path.parent/'evidence.json').items())
            a['monitor_ok']+=g['verified_running'];a['monitor_total']+=g['unreserved']
            for job in m['jobs']:
                if job['gpu_index']!=i:continue
                a['receipts']+=1
                assigned=[z for z in card if z['job']==job['name'] and z['contexts']==2]
                gap=None
                if assigned:
                    end=assigned[-1]['at']
                    one=next(z for z in card if z['at']>end and z['contexts']==1)
                    on=next(z for z in card if z['at']>=one['at'] and z['contexts']==1 and z['st'] not in ('t','T') and z['u']>0)
                    gap=round(on['at']-one['at'],3)
                alljobs.append(dict(gpu=i,phase=path.parent.name,job=job['name'],seconds=job['runtime_seconds'],peak=job['peak_gpu_memory_mib'],
                   holder_only_to_active=gap,exit_to_active=g.get('first_active_after_exit_s'),exit_to_receipt=g.get('verified_after_exit_s'),
                   loading_zero=g['loading_zero'],during_zero=g['inference_zero'],release_zero=g['release_zero'],
                   max_management_gap=m['max_v5_gap'],max_independent_gap=m['max_witness_gap']))
        devices.append(a)
    assert len(alljobs)==sum(read(f)['receipts'] for f in P.glob('*-*/audit.json'))
    return dict(start=ws[0]['at'],end=ws[-1]['at'],max_gap=round(max(gaps),4),over5=sum(x>5 for x in gaps),cards=devices,jobs=alljobs)

def check_history(ws):
    assert all(z.get('supervisor') and z['age']<20 and len(z['cards'])==4 for z in ws)
    assert all(c['sup'] and c['ctx'] for z in ws for c in z['cards'])
    assert all(z['original']==(z['at']<1797858530.5024781) for z in ws)
    assert ws[0]['original'] and not ws[-1]['original']
    assert not any(c['u']==0 or c['contexts']!=1 or c['st'] in (None,'t','T','Z') for z in ws for c in z['cards'] if not c['job'])
