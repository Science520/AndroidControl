"""Timestamped immutable content-addressed protocol, using a single lifetime clock."""
from protocol3 import *
from schedule import check_alloc
from driver import check_health
def seal(pilot):
    check_alloc();check_old()
    assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()=='bf62f933bcf9e6f537abca954e0e8ac33184a050'
    assert check_health()==(True,0) and not (P/'STOP_AFTER_PHASE').exists() and read(F/'tests.json')['pass']
    assert all((P/v).is_file() for v in ('archive.ok','more.ok','rebuilt','C.checked','A.checked','heartbeat_check.json'))
    assert read(P/'initial.json')['no_remaining_leases']
    if pilot:
        for k,h in read(OLD/'base_hashes.json').items():assert digest(ROOT/k)==h
        for n in ('P1','P2'):assert not attempt_dir(n,1).exists()
        phases=['P1','P2']
    else:
        phases=['E','M','O','G']
        assert all(not attempt_dir(n,1).exists() for n in phases)
        for n in ['P1','P2']:proof(n)
    files=list(F.glob('*.py'))+list(F.glob('*.sh'))
    files+=[F/k for k in ['tests.json','P1.md','C_replay.json','selection.json','odyssey.json','exposure.json']]
    files+=[P/k for k in ['allocation.json','ordered.json','control/start.json','control/prompt.md','inventory_inputs.json','E.gold','O.gold','C.checked','A.checked']]
    files+=[HERE/'protocol.py',HERE/'experiment.py',ARCH/'design.py',ARCH/'stats.py',ARCH/'bind.py',V2/'FINAL.sha256',V2/'gate_dev_v2.json',ARCH/'gate_dev.json',OLD/'base_hashes.json',A/'train_masked.py',MAN]
    if not pilot:files+=[F/k for k in ['LOCK.md','P2.md','P1_review.json','P2_review.json','precision.json','analysis3.py','IDEAS.md','PRIOR_ART.csv','pilot_freeze.json']]
    for ph in PHASES:
        c=cohort(ph)
        files+=[P/f'{ph}-{k}.spec' for k in (1,2)]
        files+=[P/f'{c}.{ext}' for ext in ('bound','mask','cases','req')]+[F/f'{c}_tokens.json']
        for s in policies(ph):files.extend(adapter(ph,s)/x for x in ['adapter_config.json','adapter_model.safetensors'])
    checks={str(f.relative_to(ROOT)):digest(f) for f in sorted(set(files))}
    obj=dict(utc=now(),files=checks,phases=phases,reference='bf62f933bcf9e6f537abca954e0e8ac33184a050',arms=C_ARMS,decode=DECODE,policy_seeds={ph:policies(ph) for ph in PHASES},system=T.SYSTEM,base=REV,cost={ph:count(ph) for ph in PHASES},deadline=read(P/'control/start.json')['deadline_unix'])
    m=F/('pilot_freeze.json' if pilot else 'confirmation_freeze.json')
    put(m,obj,True);put(m.with_suffix('.sha256'),digest(m)+'  '+m.name+'\n',True)
    put(P/('go.json' if pilot else 'locked.json'),dict(manifest=m.name,digest=digest(m)),True)
    log(m.name,digest(m),obj['utc'])
if __name__=='__main__':seal({'pilot':True,'confirm':False}[sys.argv[1]])
