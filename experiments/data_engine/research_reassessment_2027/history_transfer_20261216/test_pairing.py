"""End-to-end paired score smoke test on synthetic records, no file IO for outcomes."""
import stats as s
from unittest.mock import patch
from design import *
import numpy as np
def main():
    rng=np.random.default_rng(492)
    fakecases=[dict(source_id=str(i)) for i in range(1000)]
    target={str(i):{'action':'wait'} for i in range(1000)}
    def fixture(path):
        return fakecases if path.suffix=='.cases' else target
    fake={}; truth={}
    for a in ARMS:
        truth[a]=rng.integers(0,2,size=(3,1000))
        for i,x in enumerate(fakecases):
            for j,b in enumerate(SEEDS):
                fake[key(0,a,x['source_id']),b,False]={'raw':'{"action":"wait"}' if truth[a][j,i] else 'malformed'}
    sample=np.arange(1000)<345
    with patch.object(s,'get',fixture),patch.object(s,'save'),patch.object(s,'log'):
        res,d=s.score_all('A',(fake,{'rows':21000}),s.draws(1000),sample)
    assert np.array_equal(d['interaction'],truth['H']-truth['HR']-truth['T']+truth['TR'])
    assert res['overall']['H-D']['net']==int((truth['H']-truth['D']).sum())
    assert res['subset']['interaction']['net']==int(d['interaction'][:,:345].sum())
    log('PASS fully synthetic 21000-row paired replay and interaction')
if __name__=='__main__':main()
