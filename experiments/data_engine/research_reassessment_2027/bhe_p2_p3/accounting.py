"""Public aggregate accounting from private audit receipts."""
from aggregate import *
from interruption import accounting_return as evidence
from formats import tap
from collections import Counter
def provenance():
    flow=read(D/'flow')
    save('exposure_audit',[dict(source=k,episodes=v[0],same_goal=v[1],same_normalized_template=v[2],
        same_app_set=v[3],same_meta_task=v[4],any_shared_app=v[5]) for k,v in flow['overlap'].items()])
    remaining=4102;sel=[]
    for k in ['train_subset','eval_validation','eval_probe_labelled','stage4','O','N','R','no_eligible','exact','near','after_cap','selected']:
        n=flow['flow'].get(k,0);remaining-=n
        sel.append(dict(reason=k,count=n,remaining_unassigned=remaining))
    assert remaining==0
    save('selection',sel)
    save('exclusion_reasons',[dict(unit='episode',reason=z['reason'],n=z['count']) for z in sel[:-1]]+[dict(unit='step_before_first_eligible',reason=k,n=n) for k,n in flow['steps'].items()])
    save('overlap',[dict(label=k,n=v) for k,v in dict(admitted_A_hash_pool=flow['ac_hashes'],unexposed=102,normalized_disjoint=sum(read(D/'normalized_disjoint')),
        both_disjoint=flow['disjoint'],episode_overlap=0,threshold_hits_retained=0).items()])
    models=read(D/'models');inventory=[];lengths=[];ident=[];cs=read(D/'cases')
    for m in MODELS:
        gate=read(V/f'gate9_{m}_0.json')['development']['agreement'] if m!='q' else None
        for s in seeds(m):
            for a in 'SZ':
                x=models[m+str(s)+a]
                inventory.append(dict(model=m,seed=s,arm=a,rank=8,update=3000,parent_verified=1,agreement_gate='primary' if m=='q' else 'pass' if gate else 'failed'))
        inputs=read(D/(m+'.inputs'))['panels']
        for p in 'AB':
            for h in P2+P3:
                cells=[(x['inputs'],len(c['history'])) for x,c in zip(inputs[p],cs[p]) if h in x['inputs']]
                ref='R' if h in P2 else 'OO'
                n=np.array([len(x[h]['ids']) for x,y in cells])
                delta=n-np.array([len(x[ref]['ids']) for x,y in cells])
                lengths.append(dict(panel=p,model=m,cell=h,reference=ref,n=len(n),mean=n.mean(),q25=np.percentile(n,25),median=np.median(n),q75=np.percentile(n,75),maximum=n.max(),
                    mean_delta=delta.mean(),total_history_events=sum(y for x,y in cells),shown_events=0 if h.startswith('empty') else sum(y for x,y in cells)))
            for h in P2+P3:
                for other in (P2+P3)[:(P2+P3).index(h)]:
                    xs=[x['inputs'] for x in inputs[p] if h in x['inputs'] and other in x['inputs']]
                    ident.append(dict(model=m,panel=p,left=h,right=other,n=len(xs),same=sum(x[h]['ids']==x[other]['ids'] for x in xs)))
    save('format_lengths',lengths);save('input_identity',ident);save('model_inventory',inventory)
def runtime():
    ledger=read(SNAP/'production.seal');trials=[]
    for stage in ['smoke','production']:
        for f,h in (ledger if stage=='production' else read(D/'smoke.seal')).items():
            r=read(D/f)
            trials.append(dict(attempt=r['attempt'],stage=stage,block=r['block'],model=r['model'],panel=r['panel'],
                arm=r['arm'],cell=r['cell'],n=len(r['rows']),suffix_tokens=sum(len(v['ids']) for v in r['rows']),
                generation=r['gen_s'],prefill=r['prefill_s'],decode_and_overhead=r['gen_s']-r['prefill_s'],peak=r['allocated'],reserved=r['reserved']))
    df=pd.DataFrame(trials);rt=[];start=[];end=[]
    paths=sorted([d for d in (D/'attempts').iterdir() if (d/'intent.json').exists() and read(d/'intent.json')['start']<datetime.datetime.fromisoformat(read(SNAP/'observed')['date']).timestamp()],key=lambda f:read(f/'intent.json')['start'])
    for i,path in enumerate(paths):
        t=read(path/'task.json');r=evidence(path);start.append(r['start']);end.append(r['charge_end'])
        if r['kind'] not in ('unconfirmed_upper','later_upper'):assert r['contexts_restored'] and r['same_identity'] and min(r['util'][-2:])>0
        z=read(path/'init.json') if (path/'init.json').exists() else {}
        done=read(path/'done.json') if (path/'done.json').exists() else {}
        ts=df[df.attempt==path.name]
        sec=r['charge_end']-r['start']
        for block,group in (ts.groupby('block') if len(ts) else [(0,ts)]):
            # The per-attempt charge includes startup, return and verified failures.
            frac=group.generation.sum()/ts.generation.sum() if len(ts) else 1
            rt.append(dict(attempt=i+1,worker='W'+str(1+r['physical']),stage=t['stage'],block=block,model=t['model'],receipt=r['kind'],exit=r['exit_code'] if r['exit_code'] is not None else -2,
                n=group.n.sum(),tokens=group.suffix_tokens.sum(),seconds=sec*frac,load=z.get('load_s',0)*frac,
                prep=(z.get('imports_s',0)+z.get('pixel_read_s',0))*frac,switch=sum(x['seconds'] for x in done.get('switches',[]))*frac,
                prefill=group.prefill.sum(),decode_overhead=group.decode_and_overhead.sum(),generation=group.generation.sum(),
                peak_bytes=int(group.peak.max()) if len(group) else -1,reserved_bytes=int(group.reserved.max()) if len(group) else -1,returned=int(r['contexts_restored'])))
    save('runtime',rt)
    save('failures',[dict(stage='smoke',model=m,issue='unresolved_generation_defaults',replies=0,returned=1,recovery='effective_values_rechecked') for m in 'ge']+
          [dict(stage='prelaunch',model='all',issue='allocation_script_import_path',replies=0,returned=-1,recovery='local_python_path_corrected')]+[dict(stage='production',model='q',issue='unexpected_context',replies=int(df[df.attempt==p.name].n.sum()),returned=int(evidence(p)['contexts_restored']),recovery=evidence(p)['kind']) for p in paths if p.name.startswith('production-q-') and (p/'intent.json').exists() and not (p/'done.json').exists()])
    save('determinism',[dict(stage=stage,**x) for stage in ('smoke','production') for x in read(D/'smoke.checks' if stage=='smoke' else SNAP/'native_checks')])
    wall=max(end)-min(start)
    timeline=defaultdict(list)
    for d in paths:
        if d.name.startswith('production-'):
            receipt=evidence(d)
            timeline[receipt['physical']].append((receipt['start'],receipt['charge_end']))
    for k in timeline:timeline[k].sort()

    put(O/'elapsed.json',dict(wall_seconds=wall,disjoint_device_seconds=sum(x['seconds'] for x in rt),production_gaps_seconds_by_worker={str(k+1):sum(b[0]-a[1] for a,b in zip(seq,seq[1:])) for k,seq in timeline.items()},
        excluded_smoke=1152,additional_solo_calls=8))
    prod=df[df.stage=='production'].groupby(['model','panel','block','arm','cell']).n.sum()
    coverage=[]
    for r in pd.read_csv(O/'summary.csv').to_dict('records'):
        k=tuple(r[t] for t in ('model','panel','block','arm','cell'))
        planned=len(seeds(k[0]))*(57 if k[1]=='B' else 303 if k[-1] in ['TJ','TP'] else 400)
        archived=k[:3]==('q','A',2)
        n=planned if archived else prod[k]
        assert r['n']<=n<=planned
        coverage.append(dict(zip(['model','panel','block','arm','cell'],k),expected=planned,produced=0 if archived else n,reused=n if archived else 0,
            sealed=n,scored=n,incomplete=planned-n,paired_analysis=r['n'],released_in_aggregate=n))
    save('coverage',coverage)
if __name__=='__main__':provenance();runtime()
