"""Score a fully sealed model, with independent v9 checks. Never open a partial run."""
from study import *
from measure import strict,tests
def run(m):
    assert not os.environ.get('CUDA_VISIBLE_DEVICES')
    tests(True)
    seal=read(D/(m+'.sealed'))
    assert len(seal)==(6336 if m=='q' else 8112)
    cs=read(D/'cases');refs=read(D/'references')
    out=[];seen=set()
    for f,h in seal.items():
        assert digest(D/f)==h
        r=read(D/f);p=r['panel']
        assert r['model']==m
        for row in r['rows']:
            x=cs[p][row['i']];target=refs[p][x['source_id']]
            key=(m,p,r['seed'],r['arm'],r['cell'],row['i'])
            assert key not in seen;seen.add(key)
            scores=strict(row['text'],r['cell'],target,row['cap'],x['history'],True)
            out.append([key,scores])
    assert len(out)==read(D/'freeze2.json')['expected'][m]
    put(D/(m+'.block'),dump(out))
    log('Independent block verified',m,len(out))
if __name__=='__main__':run(sys.argv[1])
