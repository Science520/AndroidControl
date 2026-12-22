import numpy as np
from itertools import product
x=np.array([[1,i,j,i*j]for i,j in product(range(2),repeat=2)])
assert np.linalg.matrix_rank(x)==4
h=x[[0,3],:3]
assert np.linalg.matrix_rank(h)==2
assert not (h@[0,1,-1]).any()
for a,b in product((-1,1),repeat=2):
    y=np.array([-1,b,a,1])
    assert np.allclose(x@np.linalg.solve(x,y),y)
r=np.random.default_rng(9)
for _ in range(1000):
    w=r.standard_normal(4)
    y=x@w
    assert np.isclose(y[1]+y[2]-y[3]-y[0],-w[3])
    w[3]=0
    z=x@w
    assert np.isclose(z[1]+z[2],z[3]+z[0])
    d=r.normal()
    assert np.allclose(x@(w+[0,d,-d,0])-z,[0,-d,d,0])
print('Rank, four sign patterns and 1,000 interaction and shift tests passed')
