"""CPU verification. Use --private for raw shards and all crossed draws."""
from core import *
from collections import Counter,defaultdict
import csv,math
import numpy as np
from scipy.stats import t

def table(k):return list(csv.DictReader((O/(k+'.csv')).open()))
def close(x,y):assert math.isclose(float(x),float(y),rel_tol=1e-9,abs_tol=1e-10),(x,y)
def meta():
    f=read(O/'freeze.json')
    assert f['run']==RUN and f['eligible']==read(O/'coverage.json')['eligible']
    assert len(f['eligible'])==41 and f['tests']==['d_S','D']
    for base,k in [(B,'code'),(O,'inputs')]:
        for p,h in f[k].items():assert digest(base/p)==h,p
    for stage,count in [('smoke',32),('production',1312)]:
        j=read(O/(stage+'.json'))
        assert j['config']==digest(O/'freeze.json') and j['count']==count
        for r in j['receipts']:
            assert r['exit_code']==0 and r['contexts_restored'] and r['same_identity'] and min(r['util'][-2:])>0
            assert r['start']>datetime.datetime.fromisoformat(f['dated']).timestamp()
    assert read(O/'production.json')['seal']==read(O/'scoring.json')['seal']
    assert read(O/'production_settings.json')['smoke']==digest(O/'smoke.json')
    c=read(O/'cases.json')
    assert len({z['id'] for z in c})==400 and sum(z['taps'] for z in c)==470
    assert [z['i'] for z in c if z['reason']=='eligible']==f['eligible']
    assert [(x['i'],int(x['eligible'])) for x in table('lengths')]==[(str(i),int(i in f['eligible'])) for i in range(400)]
    for z in table('lengths'):
        for h in ('R','N'):
            if z[h]:
                assert int(z[h])+96<=2048
                for k in ('R','Q4','Q7'):assert int(z[h])-int(z[k])==int(z[h+'_minus_'+k])
    for name,rows in [('aggregate',4),('per_seed',32)]:
        v=table(name);assert len(v)==rows
        for r in v:
            assert int(r['Y'])+int(r['W'])+int(r['I'])==int(r['n'])==1312//rows
            for k in r:
                if k.endswith('_rate'):close(r[k],int(r[k[:-5]])/int(r['n']))
    cells={(int(r['seed']),r['arm']+r['cell']):r for r in table('per_seed')}
    for r in table('aggregate'):
        for k in 'Y A I M extra filtered truncated W'.split():
            assert sum(int(cells[s,r['arm']+r['cell']][k]) for s in SEEDS)==int(r[k])
    by=defaultdict(list)
    for s,r in zip(SEEDS,table('paired_seeds'),strict=True):
        sr,sn,zr,zn=[int(cells[s,k]['Y']) for k in ['SR','SN','ZR','ZN']]
        assert int(r['seed'])==s and int(r['n'])==41
        for key,val in dict(d_S=sn-sr,d_Z=zn-zr,D=zn-sn-zr+sr,gap_R=zr-sr,gap_N=zn-sn).items():
            assert int(r[key+'_count'])==val
            close(r[key+'_pp'],val*100/41)
            by[key].append(val*100/41)
    estimates={r['contrast']:r for r in table('estimates')}
    pv=[]
    for k,vals in by.items():
        v=np.asarray(vals);r=estimates[k];mu=sum(vals)/8
        se=math.sqrt(sum((z-mu)**2 for z in vals)/56)
        close(mu,r['estimate_pp']);close(mu-2.3646242515927844*se,r['lo']);close(mu+2.3646242515927844*se,r['hi'])
        if k in ['D','d_S']:
            p=2*t.cdf(-abs(mu/se),7) if se else 1.
            close(p,r['p']);pv.append((p,k))
    (p,a),(q,b)=sorted(pv)
    close(min(1,2*p),estimates[a]['holm']);close(min(1,max(2*p,q)),estimates[b]['holm'])
    report=read(O/'runtime.json')
    for k,field in [('guard_gpu_h','guard_s'),('through_return_gpu_h','through_return_s')]:
        close(sum(float(r[field]) for r in table('runtime'))/3600,report['all'][k])
    if (O/'checksums.json').exists():
        for k,h in read(O/'checksums.json').items():assert digest(B/k)==h,k
    log('PASS freeze, cases, denominators, rates, paired estimands, intervals, Holm, receipts and hours')
    return cells,estimates

def private(cells,est):
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    f=read(O/'freeze.json');ids=f['eligible']
    assert digest(D/'assignment.json')==f['assignment']
    for p,h in read(O/'runtime.json')['raw'].items():assert digest(D/p)==h
    cards=read(D/'assignment.json')
    weights={(r['seed'],r['arm']):r['weight'] for r in read(O/'adapters.json')}
    for p in D.glob('attempts/*'):
        task=read(p/'task.json');done=read(p/'done.json')
        assert read(p/'intent.json')['task']==digest(p/'task.json')
        expected=[(task['seeds'][0],a) for a in 'SZS']+[(s,a) for s in task['seeds'] for a in dict.fromkeys(k[0] for k in orders(s))]
        assert [(r['seed'],r['arm']) for r in done['switches']]==expected
        assert all(r['weight']==weights[r['seed'],r['arm']] and r['tensors']==144 for r in done['switches'])
    assert digest(D/'inputs.json')==read(O/'matching.json')['inputs']
    inputs=read(D/'inputs.json')
    assert digest(D/'ax.json')==read(O/'coverage.json')['ax_digest']
    assert digest(D/'scores.jsonl')==read(O/'scoring.json')['score']
    scored=[json.loads(l) for l in (D/'scores.jsonl').read_text().splitlines()]
    rows={(x['seed'],x['arm']+x['cell'],x['i']):x for x in scored}
    assert len(rows)==len(scored)==1312
    for stage in ['smoke','production']:
        p=D/(stage+'.seal');assert digest(p)==read(O/(stage+'.json'))['seal']
        sealed=read(p)
        assert set(sealed)=={str(z.relative_to(D)) for z in (D/stage).glob('*/*/*.json')}
        for fn,h in sealed.items():
            assert digest(D/fn)==h
            b=read(D/fn);s,a,m=b['seed'],b['arm'],b['mode']
            assert cards[s%2]['uuid']==b['device'] and weights[s,a]==b['weight']
            assert digest(O/'freeze.json')==b['config']
            for offset,r in enumerate(b['rows']):
                i=r['i'];z=inputs[str(i)][m]
                assert i==sorted(ids,key=lambda j:sha('history-transfer-v1|'+str(j)))[8*b['batch']+offset]
                assert sha(dump(z))==r['sig'] and sha(dump([r['ids'],r['text']]))==r['hash']
                if stage=='production':
                    row=rows[s,a+m,i]
                    assert row['sig']==r['sig'] and row['truncated']==r['cap']
    for (s,k),c in cells.items():
        for m in 'Y A I M extra filtered truncated W'.split():
            assert sum(rows[s,k,i][m] for i in ids)==int(c[m])
    # Reconstruct bootstrap using explicit sampled index lists and four cell totals.
    rng=np.random.default_rng(20261230)
    n=len(ids);ns=rng.multinomial(8,[1/8]*8,size=10000);ne=rng.multinomial(n,[1/n]*n,size=10000)
    Y=np.array([[[rows[s,k,i]['Y'] for i in ids] for s in SEEDS] for k in ['SR','SN','ZR','ZN']])
    draw=[]
    for u,v in zip(ns,ne,strict=True):
        a,b,c,d=Y[:,np.repeat(np.arange(8),u)][:,:,np.repeat(np.arange(n),v)].sum((1,2))
        draw.append([b-a,d-c,d-b-c+a,c-a,d-b])
    assert digest(D/'draws.json')==read(O/'analysis.json')['draws_sha256'] and np.array_equal(draw,read(D/'draws.json'))
    for k,x in zip(['d_S','d_Z','D','gap_R','gap_N'],np.array(draw).T,strict=True):
        lo,hi=np.quantile(x,[.025,.975])*100/(8*n)
        close(lo,est[k]['boot_lo']);close(hi,est[k]['boot_hi'])
    assert all(not p.stat().st_mode&0o077 for p in [D,*D.rglob('*')])
    log('PASS raw hashes, assignment, 144-tensor switches, all cell counts, all 50,000 bootstrap values, private permissions')
if __name__=='__main__':
    x=meta()
    if '--private' in sys.argv:private(*x)
