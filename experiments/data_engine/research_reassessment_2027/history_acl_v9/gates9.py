"""Check historical development decisions and keep the proposed field test separate."""
from pathlib import Path
import csv,json
W=Path(__file__).resolve().parent
V5=W.parent/'history_acl_v5'
V8=W.parent/'history_acl_v8'
def read(p):
    return json.loads(p.read_bytes())

def agreement_gate(rows):
    """The legacy check must pass separately for both requested keys."""
    if len(rows)!=4 or {(r['form'],r['key']) for r in rows}!={(f,k) for f in 'DH' for k in 'ak'}:
        raise ValueError('missing or duplicate development cell')
    passed=True
    for r in rows:
        n,click,min_y=(200,145,95) if r['form']=='D' else (400,290,219)
        if (r['n'],r['clicks'])!=(n,click):
            raise ValueError('unexpected development denominator')
        ok=100*r['valid']>=95*n and r['agreement']>=min_y and 10*r['hits']>=3*click
        if 'passed' in r and ok!=r['passed']:
            raise ValueError('archived decision mismatch')
        passed &= ok
    return passed

def field_gate(*,complete,shortened=None,status=None):
    """Each input is (event count, total replies). No imputation for missing cells."""
    for cell in [complete,shortened,status]:
        if cell is not None:
            n,d=cell
            if type(n)!=int or type(d)!=int or not 0<=n<=d or d==0:
                raise ValueError('bad count')
    if complete is None or shortened is None or status is None:
        return 'untested'
    if complete[0]*100<95*complete[1]:
        return 'invalid'
    if any(100*n>=5*d for n,d in [shortened,status]):
        return 'informative'
    return 'uninformative'

def get_v5(job,base):
    batch=job[5:-2].replace('_','-')
    task=read(V5/'private'/batch/'launch.json')['tasks'][job]
    assert task['base']==base
    return [dict(form=r['z'],key=r['o'],n=r['n'],valid=r['v'],agreement=r['y'],clicks=r['click'],
                 hits=r['ground'],passed=r['ok']) for r in read(V5/(job+'.gate.json'))]

def table():
    groups=[]
    for name,job,base in [('UI-TARS-1.5-7B','acl5_qfit3_1_3','t'),('Qwen3.5-9B (one fit)','acl5_qfit3_1_0','q'),
                          ('Gemma3-4B-IT','acl5_gdev502_1_0','g')]:
        groups.append((name,get_v5(job,base),None))
    for seed in (413,414):
        path=V8/'private'/f'dpilot{seed}-1'/f'acl8_dpilot{seed}_1_0'/'scores'
        data=read(path)
        assert len(data)==1200 and all(x['panel']=='dev' for x in data)
        assert len({(x['cell'],x['i']) for x in data})==1200
        rows=read(V8/f'D_{seed}.json')
        for r in rows:
            subset=[x for x in data if x['cell'][0]==r['form'] and x['cell'][2]==r['key']]
            assert [r[k] for k in ('n','valid','agreement','clicks','hits')]==[
                len(subset),sum(1-x['I'] for x in subset),sum(x['Y'] for x in subset),
                sum(x['click'] for x in subset),sum(x['Y'] for x in subset if x['click'])]
        groups.append((f'SmolVLM2-2.2B seed {seed}',rows,data))
    for name,rows,data in groups:
        passed=agreement_gate(rows)
        for form in 'DH':
            counts={k:sum(r[k] for r in rows if r['form']==form) for k in ('n','valid','agreement','clicks','hits')}
            missed_type=missed_location=''
            if data:
                clicks=[x for x in data if x['cell'][0]==form and x['click']]
                declared=[x for x in clicks if x['decl']=='click']
                missed_type=len(clicks)-len(declared)
                assert all(x['V'] for x in declared)
                missed_location=len(declared)-counts['hits']
            yield dict(model=name,condition=form,**counts,other_or_invalid=missed_type,
                       declared_click_miss=missed_location,legacy_gate=passed,
                       v9_field_gate=field_gate(complete=(counts['valid'],counts['n']) if form=='H' else None))

if __name__=='__main__':
    assert field_gate(complete=(95,100))=='untested'
    for v,m,e,out in [(95,5,0,'informative'),(95,0,5,'informative'),(94,10,0,'invalid'),(99,4,4,'uninformative')]:
        assert field_gate(complete=(v,100),shortened=(m,100),status=(e,100))==out
    rows=list(table())
    with (W/'development9.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    print('Verified legacy gates and proposed field thresholds on CPU.')
