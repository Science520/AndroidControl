from flow4 import *
import csv
def save(name,rows):
    with (W/name).open('w') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(rows)
def summary(final=False):
    t=totals()
    out=[];training=[]
    for name,(req,n,h,done) in t.items():
        if not done:
            assert not final;continue
        p=Q/name
        z=read(p/'audit.json')
        assert z['verified'] and z['receipts']==len(z['jobs'])
        tasks=read(p/'launch.json')['tasks']
        out.append(dict(lease=name,ok=z['success'],charged_h=h,charged_paths=req,charged_exposures=n,receipts=z['receipts'],evidence=z['evidence']))
        for j,v in tasks.items():
            a=p/j
            if not (a/'fit.json').exists():continue
            r=read(a/'fit.json');g=read(a/'generation.json') if (a/'generation.json').exists() else {}
            training.append(dict(job=j,base=v['base'],seed=v['seed'],arm=v['c'],steps=r['steps'],trainable=r['trainable'],exposures=r['exposures'],seconds=r['seconds'],peak_gib=r['peak']/2**30,init=r['init'],final=r['last'],audit=digest(a/'exposures'),verified=(a/'checked.json').exists(),gen=g.get('r',0),gen_seconds=g.get('seconds',0),gen_peak_gib=g.get('peak',0)/2**30))
    if out:save('receipts.csv',out)
    if training:save('fits.csv',training)
    if final:
        assert not read(MAN.parent/'private/allocations.json') and all(u[3] for u in t.values())
        v=coverage();save('gpu.csv',v['cards']);save('handoffs.csv',v['jobs'])
        put(Q/'coverage.json',v)
    print('Completed',len(out),'charged GPU h',sum(r['charged_h'] for r in out),'exposures',sum(r['charged_exposures'] for r in out),'requests',sum(r['charged_paths'] for r in out))
if __name__=='__main__':summary(len(sys.argv)>1)
