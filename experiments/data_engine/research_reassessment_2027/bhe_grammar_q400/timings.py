from summary_stats import *
def timings(stages):
    rows=[];account=[];batches=[];inits=[]
    for stage in stages:
        z=read(O/(stage+'.json'))
        assert z['seal']==digest(D/(stage+'.seal'))
        for f,h in read(D/(stage+'.seal')).items():
            assert digest(D/f)==h
            b=read(D/f)
            replies=b.pop('rows')
            assert len(replies)==8 and sum(len(x['ids']) for x in replies)==b['generated']
            b.update(n=len(replies),callbacks=sum(r['callbacks'] for r in replies))
            assert (b['callbacks']>0)==(b['mode']=='G')
            batches.append(b)
        for path in sorted(D.glob('attempts/'+stage+'-*')):
            r=read(path/'receipt.json');t=read(path/'task.json');intent=read(path/'intent.json')
            assert digest(path/'task.json')==intent['task'] and r['start']==intent['start']
            assert r['device']==intent['card']['uuid'] and r['contexts_restored'] and r['same_identity'] and min(r['util'][-2:])>0
            assert r['epoch']>=r['end']>=r['start']
            account.append(dict(stage=stage,attempt=path.name,gpu=t['gpu'],uuid=r['device'],start=r['start'],worker_end=r['end'],verified=r['epoch'],return_s=r['epoch']-r['end'],gpu_h=(r['epoch']-r['start'])/3600,exit_code=r['exit_code'],checks=r['checks'],holder_restored=True,final_util=r['util'][-1]))
            if r['exit_code']==0:
                init=read(path/'init.json');done=read(path/'done.json')
                assert ''.join(z['arm'] for z in done['switches'][:3])=='SZS'
                assert all(z['tensors']==144 for z in done['switches'])
                init.pop('switch_test');dev=init.pop('device')
                inits.append(dict(stage=stage,attempt=path.name,gpu=t['gpu'],model=dev[2],power_W=dev[4],driver=dev[5],**init,worker_s=done['total_s'],switch_s=sum(v['seconds'] for v in done['switches']),cache_hits=done['cache'][0],cache_misses=done['cache'][1]))
        log('verified timing and restoration',stage,z['count'])
    df=pd.DataFrame(batches)
    for groups in [['stage','mode'],['stage','mode','arm'],['stage','mode','device'],['stage','mode','device','arm']]:
        for key,d in df.groupby(groups):
            w=d[d.warm]
            sec=w.generate_s.sum();n=w.n.sum()
            assert len(w)>0
            rows.append(dict(arm='all',device='all')|dict(zip(groups,key))|dict(total_replies=d.n.sum(),batch_size=8,batches=len(d),warm_batches=len(w),warm_replies=n,warm_tokens=w.generated.sum(),
                warm_gen_s=sec,warm_e2e_s=w.elapsed_s.sum(),warm_mask_s=w.mask_s.sum(),warm_prep_s=w.prep_s.sum(),
                replies_s=n/sec,tokens_s=w.generated.sum()/sec,e2e_replies_s=n/w.elapsed_s.sum(),median_batch_s=w.elapsed_s.median(),p95_batch_s=w.elapsed_s.quantile(.95),
                median_generate_s=w.generate_s.median(),p95_generate_s=w.generate_s.quantile(.95),
                peak_allocated_GiB=d.allocated.max()/2**30,peak_reserved_GiB=d.reserved.max()/2**30,
                warmup_generate_s=d[~d.warm].generate_s.sum(),callback_calls=d.callbacks.sum()))
    return {'timing.csv':frame(rows),'receipts.csv':frame(account),'initialization.csv':frame(inits),'batch_timing.csv':frame(df.drop(columns=['config','weight','run']))}
if __name__=='__main__':
    stages=['smoke','pilot','production'][:int(sys.argv[1]) if len(sys.argv)>1 else 3]
    for k,v in timings(stages).items():put((O if len(stages)==3 else D)/k,v)
