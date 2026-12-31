"""Summarize private technical receipts without paths or device identity."""
from study import *
import csv,collections,statistics
def main():
    under=collections.defaultdict(list)
    for f in D.glob('util-*.csv'):
        for s,i,g,v in csv.reader(f.open()):
            epoch=datetime.datetime.strptime(s.strip(),'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=datetime.timezone.utc).timestamp()
            under[int(i)].append((epoch,int(g),int(v)))
    records=[]
    for p in sorted((D/'attempts').iterdir()):
        t=read(p/'task.json');r=read(p/'receipt.json')
        stage=t['stage'];card=read(D/'assignment.json')[t['gpu']]
        assert r['same_identity'] and r['contexts_restored'] and min(r['util'][-2:])>0
        assert card['uuid']==r['device']
        assert t['assignment']==digest(D/'assignment.json')
        assert t['config']==digest(D/'freeze.json')
        assert r['exit_code']==0
        d=read(p/'done.json')
        weights={(v['seed'],v['arm']):v['weight'] for v in read(D/'adapters.json')}
        seq=[(t['seeds'][0],a) for a in 'SZS']+[(s,a) for s in t['seeds'] for a in dict.fromkeys(x[0] for x in orders(s))]
        assert seq==[(v['seed'],v['arm']) for v in d['switches']]
        assert all(v['tensors']==144 and weights[v['seed'],v['arm']]==v['weight'] for v in d['switches'])
        blocks=[read(D/f) for f in read(D/(stage+'.seal')) if int(f.split('/')[1]) in t['seeds']]
        assert all(b['attempt']==p.name and b['device']==card['uuid'] for b in blocks)
        a=min(b['start'] for b in blocks);b=max(b['end'] for b in blocks)
        util=[g for epoch,g,v in under[card['index']] if r['start']<=epoch<r['end']]
        active=[g for epoch,g,v in under[card['index']] if a<=epoch<=b]
        sec=sum(x['generate_s'] for x in blocks);n=sum(len(x['rows']) for x in blocks)
        assert active and util and max(active)>0
        records.append(dict(stage=stage,worker=t['gpu']+1,checks=r['checks'],actors=len(card['members']),return_verified=1,exit_code=r['exit_code'],
              rows=n,batches=len(blocks),charged_s=r['epoch']-r['start'],guard_s=r['end']-r['start'],batch_span_s=b-a,
              generation_s=sec,replies_per_s=n/sec,tokens=sum(x['generated'] for x in blocks),
              allocated_bytes=max(x['allocated'] for x in blocks),reserved_bytes=max(x['reserved'] for x in blocks),
              utilization_samples=len(util),zero_samples=util.count(0),active_samples=len(active),active_zero=active.count(0),
              active_mean=statistics.mean(active),switches=len(seq)))
    import io
    buf=io.StringIO();w=csv.DictWriter(buf,fieldnames=list(records[0]),lineterminator='\n')
    w.writeheader();w.writerows(records)
    put(O/'runtime.csv',buf.getvalue())
    for label,subset in [('smoke',records[-1:]),('production',records[:-1]),('total',records)]:
        n=sum(r['rows'] for r in subset)
        assert n==dict(smoke=272,production=35952,total=36224)[label]
        log(label,n,sum(r['charged_s'] for r in subset)/3600,n/sum(r['generation_s'] for r in subset),max(r['allocated_bytes'] for r in subset)/2**30)
if __name__=='__main__':main()
