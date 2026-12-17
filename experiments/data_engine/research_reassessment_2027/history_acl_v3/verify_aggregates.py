"""Stand-alone CPU check of public aggregates. Python standard library only."""
import csv,json,math,sys
from pathlib import Path
D=Path(__file__).resolve().parent
def objects(c,f):
    with (D/(c+'_'+f+'.csv')).open() as s:return list(csv.DictReader(s))
def check(c):
    a={(z['policy'],z['arm']):z for z in objects(c,'arms')}
    p={(z['policy'],z['comparison']):z for z in objects(c,'paired')}
    flow={(z['policy'],z['before'],z['after'],z['source'],z['dest']):int(z['n']) for z in objects(c,'transitions')}
    eff={z['metric']:z for z in objects(c,'effects') if z['group']=='all'}
    metrics='Y A V AV VY I W free missing far pointer_err alias'.split()
    nums=lambda d,k:int(d[k])
    for (s,t),z in a.items():
        assert nums(z,'n')==sum(nums(z,k) for k in 'IWY')
        assert nums(z,'Y')==nums(z,'A')-nums(z,'AV')-nums(z,'VY')
        assert nums(z,'V')==nums(z,'Y')+nums(z,'VY') and nums(z,'AV')<=nums(z,'I')
        if s=='all':
            m=[r for (k,j),r in a.items() if k!='all' and j==t]
            for f in metrics+['n']:
                assert sum(nums(r,f) for r in m)==nums(z,f)
                if f!='n':assert math.isclose(float(eff[f+'_'+t]['est']),100*nums(z,f)/nums(z,'n'),abs_tol=1e-8)
    for (s,t),z in p.items():
        b,h=t.split('-');n=nums(z,'n')
        for u in 'IWY':
            assert sum(flow[s,h,b,u,v] for v in 'IWY')==nums(a[s,h],u)
            assert sum(flow[s,h,b,v,u] for v in 'IWY')==nums(a[s,b],u)
        assert nums(z,'wins')==sum(flow[s,h,b,v,'Y'] for v in 'IW') and nums(z,'losses')==sum(flow[s,h,b,'Y',v] for v in 'IW')
        assert nums(z,'Y')==nums(z,'wins')-nums(z,'losses')
        for f in metrics:
            assert nums(z,f)==nums(a[s,b],f)-nums(a[s,h],f)
            if s=='all':assert math.isclose(float(eff[f+'_'+t]['est']),100*nums(z,f)/n,abs_tol=1e-8)
    if c=='C':
        r=p['all','T_kind-T']
        assert [nums(r,k) for k in ['Y','A','AV','VY','W','same_win','same_loss']]==[324,19,-456,151,269,321,12]
        assert all(nums(a['all',k],'I')==0 for k in ['H','H_event','H_kind'])
    if c!='A':
        for k in ('event','kind'):
            assert math.isclose(float(eff['interaction_'+k]['est']),float(eff['I_H_'+k+'-H']['est'])-float(eff['I_T_'+k+'-T']['est']),abs_tol=1e-8)
        x,y=eff['Y_T-D'],eff['Y_T_kind-D']
        flip=float(x['adjhi'])<0<float(y['adjlo'])
        print(c,'point estimates',*(round(float(eff[k]['est']),3) for k in ['Y_T-D','Y_T_event-D','Y_T_kind-D','Y_T_kind-T']),'interval rule',flip)
        if c=='E':assert flip==json.loads((D/'verdict.json').read_text())['E']['joint']
    print(c,'accounted for',sum(nums(v,'n') for (s,_),v in a.items() if s=='all'))
def probe(c):
    m={u['metric']:float(u['est']) for u in objects(c,'probe') if u['group']=='all'}
    for h in 'TH':
        assert abs(m[h+'S']-(m[h+'Xp']-m[h+'Zp']+m[h+'Zq']-m[h+'Xq'])/2)<1e-7
        assert abs(m[h+'NC']-m[h+'Xr']+m[h+'Zr'])<1e-7
    assert abs(m['deltaS']-m['TS']+m['HS'])<1e-7 and abs(m['deltaNC']-m['TNC']+m['HNC'])<1e-7
    for z in objects(c,'mass'):
        assert abs(sum(float(z[k]) for k in ('mean','close','continue_mass'))-1)<1e-6 and float(z['first_div_error'])<1e-4
    print(c,'crossovers and probability mass verified')
if __name__=='__main__':
    for c in ('AC' if '--archive' in sys.argv else 'ACEOG'):check(c)
    for c in (['P1','P2'] if '--archive' in sys.argv else ['P1','P2','M']):probe(c)
