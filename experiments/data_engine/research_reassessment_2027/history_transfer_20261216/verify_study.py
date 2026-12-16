"""Read-only review after sign-off. No inference. Do not access B outcomes."""
from stats import *
import csv, re

def readcsv(file):
    with (N/file).open() as f:return list(csv.DictReader(f))

def quantify(x,weights,record):
    # Rows represent complete episodes, columns represent fixed adapters.
    n=x.shape[0]
    e=x.sum(axis=1,dtype=np.int32)
    b=weights@e
    limits=np.quantile(b,[.025,.975])*100/x.size
    assert np.array_equal(limits,[record['lo'],record['hi']])
    assert int(x.sum())*100/x.size==record['pp'] and len(x)==record['n']==n
    assert [int(z)*100/n for z in x.sum(axis=0)]==record['seeds']
    assert ((x>0).sum(), (x<0).sum(), (x==0).sum())==(record['wins'],record['losses'],record['ties'])
    assert (e>0).sum()==record['episode_wins'] and (e<0).sum()==record['episode_losses']
    assert record['net']==x.sum() and record['draws']==len(weights)

def review():
    for name in ('A','dev'):
        gatefile=N/f'gate_{name}.json'
        assert digest(gatefile)==get(N/f'gate_{name}_digest.json')['sha256']
        assert not (gatefile.stat().st_mode & 0o222)
        proof=get(gatefile)['proof']
        d=J/name
        assert all((d/f'{k}.exit').read_text().strip()=='0' for k in ['v5','driver'])
        assert {f.stem:digest(f) for f in d.glob('*.jsonl')}==proof['outputs']
        assert digest(N/f'{name}_gpu.json')==proof['gpu']
        gpu=get(N/f'{name}_gpu.json')
        assert gpu['verified'] and gpu['success'] and gpu['receipts']==(3 if name=='A' else 1)
        assert digest(d/'evidence.json')==gpu['evidence']
        assert all(digest(ROOT/k)==h for k,h in get(d/'evidence.json').items())
        end=get(d/'end.json')
        assert end['verified'] and end['outstanding_suspensions']==0 and not end['anomalies']
    assert not any((J/m).exists() or (N/(m+'_scores.json')).exists() for m in ('B3','B9'))
    assert not (N/'transfer.json').exists() and not get(N/'gate_dev.json')['pass']
    assert get(N/'gate_dev.json')['proof']['rows']==480
    assert sum(int(v['n']) for v in readcsv('dev_review.csv'))==480
    gate_a=get(N/'gate_A.json')
    assert gate_a['pass'] and all(gate_a['checks'].values())
    assert digest(N/'A_scores.json')==gate_a['score_sha'] and digest(N/'FREEZE.sha256')==gate_a['freeze']
    r=get(N/'A_scores.json')
    assert gate_a['H_D']==r['overall']['H-D'] and gate_a['H_R2']==r['overall']['H-R2']
    cases=get(J/'A.cases')
    gold=get(J/'A.gold')
    obs={(v['id'],s):v['raw'] for s in SEEDS for v in rows(J/'A'/f'{s}.jsonl')}
    assert len(obs)==gate_a['proof']['rows']==21000
    data={}
    for a in ARMS:
        values=[[independent(obs[sha(f"0|{a}|"+c['source_id']),s],gold[c['source_id']]) for s in SEEDS] for c in cases]
        data[a]=np.array([[int(ok) for ok,t in row] for row in values],np.int32)
        c=r['cells'][a]
        types=[t for row in values for _,t in row]
        assert c['invalid']==types.count('invalid')
        for t,tag in [('open_app','launch'),('click','click'),('wait','wait')]:
            assert sum((not ok) and typ==t for row in values for ok,typ in row)==c['wrong_'+tag]
    h,d,r2,u,t,hr,tr=(data[k] for k in ('H','D','R2','U2','T','HR','TR'))
    contrasts={'H-D':h-d,'H-R2':h-r2,'H-U2':h-u,'T-D':t-d,'H-T':h-t,'H-HR':h-hr,'T-TR':t-tr,'interaction':(h-t)-(hr-tr)}
    b=get(J/'A.bound')
    subset=np.array([all(b[i+a]['ids']!=b[i+a+2]['ids'] and len(b[i+a]['ids'])==len(b[i+a+2]['ids']) for a in (3,4)) for i in range(0,len(b),7)])
    assert subset.sum()==r['subset_n']==345
    for label,mask in [('overall',np.ones(len(cases),bool)),('subset',subset)]:
        n=int(mask.sum())
        gen=np.random.default_rng(20261216)
        w=np.empty((10000,n),dtype=np.int32)
        for i in range(len(w)):w[i]=np.bincount(gen.choice(n,n,replace=True),minlength=n)
        if label=='overall':
            for a in ARMS:quantify(data[a],w,r['cells'][a]['accuracy'])
        for t,v in r[label].items():quantify(contrasts[t][mask],w,v)
    for row in readcsv('effects.csv'):
        target=r[row['group']][row['contrast']]
        for f in ['pp','lo','hi','n','wins','losses','ties','net']:assert float(row[f])==target[f]
    for row in readcsv('agreement.csv'):
        v=r['cells'][row['arm']]
        assert float(row['agreement_pct'])==v['accuracy']['pp']
        for f in ['invalid','wrong_click','wrong_wait','wrong_launch']:assert int(row[f])==v[f]
    print('PASS A 21000 rows, 7 arms, 8 contrasts, 3 subset contrasts, all paired CIs, CSVs and errors')
    final=get(N/'final.json')
    assert final['supervisor_unchanged'] and final['no_remaining_leases'] and final['watch_uuid_match'] and not final['foreign']
    assert len(final['samples'])==3
    cover=readcsv('coverage.csv')
    assert len(cover)==4 and len(readcsv('handoff.csv'))==4
    for i,g in enumerate(cover):
        assert g['v5_ok']==g['v5_unreserved'] and int(g['unassigned_zeros'])==0
        assert float(g['max_gap_s'])<=5 and int(g['receipts'])==[2,1,1,0][i]
        for s in final['samples']:
            c=s['cards'][i]
            assert g['uuid']==c['uuid'] and c['util_pct']>0 and c['state'] not in ('T','t','Z')
    assert len(readcsv('phases.csv'))==2
    print('PASS dev 480 outputs sealed, B unopened, A and dev leases verified, final three four-card checks')
    for file in N.glob('*.md'):
        for link in re.findall(r'\]\(([^)]+)\)',file.read_text()):
            if not link.startswith(('http:','https:','#')) and link!='SHA256SUMS':
                assert (N/link.split('#')[0]).is_file(),(file.name,link)
    print('PASS local report references excluding self-generated inventory')
if __name__=='__main__':review()
