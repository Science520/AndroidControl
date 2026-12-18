"""Trace aggregate quantities to immutable outcome inputs without exposing identifiers."""
from common4 import *
import csv
def ledger():
    entries=[]
    def rec(path,loc,claim,n,value,lo,hi,status,code,inp):
        entries.append(dict(artifact=path.name,artifact_hash=hashes[path],row=loc,claim=claim,sample=n,estimate=value,lower=lo,upper=hi,status=status,code=code,input_sha256=inp))
    hashes={f:digest(f) for f in W.glob('*.csv') if f.name!='LEDGER.csv'}
    manifest=read(Q/'complete.json')
    for p,h in sorted(hashes.items()):
        base=p.stem;group=base.split('_')[0]
        if group in ('matched','LEDGER') or base in ('PRIOR_ART','counts414'):continue
        kind='descriptive';code='analyze4.py';inp=digest(Q/'complete.json')
        if group in ('Nb','Eb','Np'):
            inp=sha(dump({k:manifest['metrics'][k] for a in manifest['sets'][group].values() for k in a}))
            kind='locked descriptive' if group!='Eb' else 'locked repeated'
        elif group=='linked':code='repair4.py + analyze4.py';kind='locked controls'
        elif group=='archived':inp=sha(dump([digest(V/('private/'+f+'.metrics')) for f in 'EO']));code='archive4.py';kind='post hoc archive'
        elif group=='posthoc':code='sensitivity4.py';kind='post hoc wording'
        elif group in ('M','P2','development9'):kind='historical';code='archived tables';inp=digest(V/'FINAL.sha256')
        elif group in ('coverage','costs'):code='auditgpu.py';inp=digest(Q/'budget.jsonl')
        elif group.startswith('counts'):code='plan4.py';inp=digest(Q/(group[6:]+'.plans'))
        elif group=='precision':code='split4.py';inp=digest(V/'private/C.metrics')
        elif group in ('boot','recheck','fit'):code='support4.py or sensitivity4.py'
        for i,r in enumerate(csv.DictReader(p.open()),2):
            status=kind
            if group in ('Nb','Np') and base.endswith('_effects') and r['endpoint']=='M':
                if group=='Nb' and r['metric']=='theta':status='primary 95%'
                if (group,r['metric']) in [('Nb','50.K'),('Np','theta')]:status='secondary 97.5%'
            prefix='adj' if status.startswith('secondary') else ''
            kw=['dataset','group','metric','endpoint','c','s','cell','before','after','source','src','dest','error','instruction','phase','seed','pass','window','target','length','h','o','cost','query','arm','gpu']
            label=' '.join(str(r[k]) for k in kw if k in r)
            val=r.get('est',r.get('count',r.get('mean',r.get('rows','see entire row'))))
            rec(p,i,label or base,r.get('n',r.get('generated','see row')),val,r.get(prefix+'lo',''),r.get(prefix+'hi',''),status,code,inp)
    for base,status,code,inp in [('verdict','historical joint rule','archived analysis',V/'FINAL.sha256'),('inventory','screening','inventory4.py',Q/'N.cases'),('donor','controls','confirm4.py',Q/'pairs'),('cost','resources','auditgpu.py',Q/'budget.jsonl'),('second','independent audit','audit_labels.py',Q/'complete.json')]:
        f=W/(base+'.json');hashes[f]=digest(f);rec(f,'JSON',base,'whole table','see fields','','',status,code,digest(inp))
    for f in W.glob('*.gate.json'):
        hashes[f]=digest(f);rec(f,'JSON','D and H gate','200 episodes','see cells','','','development','score4.py',digest(Q/'gate'))
    with (W/'LEDGER.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(entries[0]));w.writeheader();w.writerows(entries)
    print('ledger rows',len(entries))
if __name__=='__main__':ledger()
