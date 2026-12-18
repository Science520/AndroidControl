"""No path to data, prompts or identifiers required."""
from pathlib import Path
import csv,json,collections,math
import numpy as np
from publish4 import line,table,effect,fmt
def verify():
    draws=table('boot_draws');support=table('boot_support')
    for f in ['Nb','Np','Eb']:
        cells={(int(a['c']),a['cell'][:3]):a for a in table(f+'_rates') if a['s']=='-1'}
        for endpoint in ['M','Y','W','I','A','wrong','free','Y10','Y20']:
            K={}
            for c in [25,50,75]:
                def p(k):return 100*int(cells[c,k][endpoint])/int(cells[c,k]['n'])
                def d(z):return (p(z+'aa')-p(z+'ka')+p(z+'kk')-p(z+'ak'))*.5
                K[c]=d('T')-d('H')
                assert abs(K[c]-float(effect(f,str(c)+'.K',endpoint)['est']))<1e-8
                for u in ['aa','ak','ka','kk']:
                    assert abs(p('H'+u)-p('T'+u)-float(effect(f,str(c)+'.detail.'+u,endpoint)['est']))<1e-8
            assert abs(K[75]-K[25]-float(effect(f,'theta',endpoint)['est']))<1e-8
        for k in ['theta','50.K']:
            a=effect(f,k);n=int(a['n'])
            v=[int(x['total']) for x in draws if x['dataset']==f and x['metric']==k for _ in range(int(x['multiplicity']))]
            t=[int(x['sixfold']) for x in support if x['dataset']==f and x['metric']==k for _ in range(int(x['frequency']))]
            assert len(t)==n and len(v)==20000
            assert abs(np.mean(t)*100/6-float(a['est']))<1e-8
            assert np.allclose(np.quantile(np.array(v)*100/(6*n),[.025,.975,.0125,.9875]),[float(a[j]) for j in ['lo','hi','adjlo','adjhi']])
        print('paired estimates',f,n)
    for f in ['Nb','Np','Eb','linked','archived']:
        old=f=='archived'
        data={(x['dataset'] if old else x['c'],x['cell']):x for x in table(f+'_rates') if old or x['s']=='-1'}
        for a in data.values():
            assert sum(int(a[k]) for k in 'IWY')==int(a['n'])
            assert int(a['Y'])+int(a['W'])==int(a['valid'])
            if not old:assert int(a['A'])-int(a['AV'])-int(a['VY'])==int(a['Y'])
        pairs=collections.defaultdict(dict)
        for x in table(f+'_flows'):
            pairs[x['dataset'] if old else x['c'],x['before'],x['after']][x['source'] if old else x['src'],x['dest']]=int(x['n'] if old else x['count'])
        for (c,b,a),v in pairs.items():
            assert len(v)==9
            n=sum(v.values())
            for k in 'IWY':
                if int(data[c,b]['n'])==n:assert int(data[c,b][k])==sum(v[k,j] for j in 'IWY')
                if int(data[c,a]['n'])==n:assert int(data[c,a][k])==sum(v[j,k] for j in 'IWY')
        print('checked marginal totals',f,len(pairs))
    for f in 'EO':
        a={x['metric']:float(x['est']) for x in table('archived_effects') if x['dataset']==f}
        assert math.isclose(a['A']-a['AV']-a['VY'],a['Y']) and math.isclose(a['interaction'],a['H-T action']-a['H-T kind'])
    costs=table('costs')
    assert (len(costs),sum(int(x['train']) for x in costs),sum(int(x['generated']) for x in costs))==(41,75214,165960)
    assert sum(int(x['updates']) for x in costs if x['phase'].startswith('fit'))==18000
    for seed in (4101,4102,4103):
        for c in ['25','50','75']:
            rows=[r for r in table('counts'+str(seed)) if r['c']==c and r['h']!='-']
            assert [sum(int(r[k]) for r in rows) for k in ['rows','past_keys']]==[6470,15462]
            assert [sum(int(r[k]) for r in rows if r['h']==r['o']) for k in ['rows','past_keys']]=={'25':[1620,3870],'50':[3246,7752],'75':[4858,11610]}[c]
    abstract=Path('paper/abstract.tex').read_text()
    assert all(fmt(row[k]) in abstract for row,k in [(effect('Nb','theta'),x) for x in ['est','lo','hi']]+[(effect(f,'50.K'),'est') for f in ['Nb','Np']])
    assert '562' in abstract and 'nine' in abstract and len([a for a in costs if a['phase'].startswith('fit')])==9
    print('PASS abstract counts, exposure schedule, costs and accounting')
if __name__=='__main__':verify()
