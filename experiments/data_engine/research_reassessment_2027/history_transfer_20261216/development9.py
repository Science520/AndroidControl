from stats9 import *
def dev_gate(valid_u,valid_f,clicks,apps,peak,clean):
    return dict(valid_U2=valid_u>=114,valid_flag=valid_f>=114,reference_clicks=clicks*100>=30*79,
                named_launches=apps>=5,headroom=peak<=.8*40*1024,no_oom=clean)
def run():
    q,proof=validated('dev')
    cases=get(J/'dev.cases')
    gold=get(J/'dev.gold')
    gpu=get(N/'dev_gpu.json')
    peak=max(gpu['jobs'][0]['peak_gpu_memory_mib'],max(v['reserved'] for v in q.values())/2**20)
    overall={}
    for native in (False,True):
        diag=[]; metrics={}
        for name in ('U2','flag'):
            valid=correct=clicks=apps=nc=na=0
            for z in cases:
                a=z['policy'] if name=='flag' else name
                sid=z['source_id']
                truth=gold[sid]
                x=q[key(0,a,sid),0,native]
                p=to_unit(x['raw']) if native else parse(x['raw'])
                ok=bool(p) and T.score(p,truth)[1]
                if not native:assert (ok,p.get('action','invalid'))==independent(x['raw'],truth)
                valid+=int(bool(p));correct+=int(ok)
                if truth['action']=='click':nc+=1; clicks+=int(ok)
                if z['policy']=='S2' and truth['action']=='open_app':na+=1;apps+=int(ok)
                if not p or (not ok and (truth['action'] in ('click','long_press') or p.get('action') in ('click','long_press'))):
                    diag.append(dict(id=x['id'],raw=x['raw'],gold=truth,arm=name,valid=bool(p)))
            assert nc==79 and na==19
            metrics[name]=dict(valid=valid,correct=correct,clicks=clicks,named=apps,n=120)
        res=dev_gate(metrics['U2']['valid'],metrics['flag']['valid'],metrics['U2']['clicks'],metrics['flag']['named'],peak,gpu['success'])
        out=[v for v in q.values() if v['native']==native]
        metrics.update(checks=res,latency={k:np.quantile([x[k] for x in out],[.5,.95]).tolist() for k in ['seconds','e2e','tokens']})
        overall['native' if native else 'common']=metrics
        save(J/'dev'/f'diagnostics_{native}.json',diag)
    passed=all(overall['common']['checks'].values())
    seal(N/'gate_dev.json',{'pass':passed,**overall,'peak_mib':peak,'proof':proof,'warm':get(J/'dev/warm.json')})
    log('dev',passed,overall)
if __name__=='__main__':run()
