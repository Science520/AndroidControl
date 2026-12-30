"""Measure worker time, guarded intervals, and sampled utilization on assigned cards."""
from core import *
import csv,io,statistics as stats,itertools

def main():
    samples={0:[],1:[]}
    for path in sorted(D.glob('util-*.csv')):
        for t,i,u,m in csv.reader(path.open()):
            ts=datetime.datetime.strptime(t,'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=datetime.timezone.utc).timestamp()
            samples[int(i)].append((ts,int(u)))
    attempts=[]
    for folder in sorted((D/'attempts').iterdir()):
        r=read(folder/'receipt.json')
        t=read(folder/'task.json')
        stage=t['stage'];i=t['gpu']
        assert r['exit_code']==0 and r['contexts_restored'] and r['same_identity']
        records=sorted([b for b in (read(D/f) for f in read(D/(stage+'.seal'))) if b['attempt']==folder.name],key=lambda b:b['start'])
        init=read(folder/'init.json')
        assert len(records) and all(b['device']==r['device'] for b in records)
        first=records[0]['start'];last=records[-1]['end'];second=records[0]['end']
        n=sum(len(b['rows']) for b in records)
        a=dict(stage=stage,gpu=i,replies=n,batches=len(records),start_utc=datetime.datetime.fromtimestamp(r['start'],datetime.timezone.utc).isoformat(),restored=r['restored'],
            guard_s=r['end']-r['start'],through_return_s=r['epoch']-r['start'],generation_s=sum(x['generate_s'] for x in records),
            batch_span_s=last-first,imports_s=init['imports_s'],load_s=init['load_s'],pixels_s=init['pixel_read_s'],
            peak_allocated_GiB=max(b['allocated'] for b in records)/2**30,peak_reserved_GiB=max(b['reserved'] for b in records)/2**30,
            checks=r['checks'],return_util_1=r['util'][-2],return_util_2=r['util'][-1])
        for k,left,right in [('guard',r['start'],r['end']),('batches',first,last),('after_first',second,last)]:
            v=[u for ts,u in sorted(samples[i]) if left<=ts<right]
            assert v
            a.update({k+'_samples':len(v),k+'_zero':v.count(0),k+'_mean':stats.mean(v),k+'_min':min(v),k+'_max_gap_samples':max([len(list(z)) for u,z in itertools.groupby(v) if u==0]+[0])})
        attempts.append(a)
    f=io.StringIO();w=csv.DictWriter(f,fieldnames=attempts[0],lineterminator='\n');w.writeheader();w.writerows(attempts)
    put(O/'runtime.csv',f.getvalue())
    def totals(s):
        n=sum(x['replies'] for x in s)
        out=dict(n=n,guard_gpu_h=sum(x['guard_s'] for x in s)/3600,through_return_gpu_h=sum(x['through_return_s'] for x in s)/3600,
              replies_per_guard_s=n/sum(x['guard_s'] for x in s),replies_per_generate_s=n/sum(x['generation_s'] for x in s),
              replies_per_batch_span_s=n/sum(x['batch_span_s'] for x in s))
        for f in ['guard','batches','after_first']:
            for k in ['samples','zero']:out[f+'_'+k]=sum(x[f+'_'+k] for x in s)
        return out
    put(O/'runtime.json',dict(all=totals(attempts),production=totals([x for x in attempts if x['stage']=='production']),
              raw={str(f.relative_to(D)):digest(f) for f in [*D.glob('util*.csv'),*D.glob('attempts/*/*.json'),*D.glob('attempts/*/worker.log')]}))
if __name__=='__main__':main()
