from conditions import *
from itertools import combinations
def groups():
    available=collections.defaultdict(list)
    for i,(x,m) in enumerate(zip(xs,idx)):available[tuple(m['grid']),len(enc('Goal: '+x['goal']+'\nPrevious actions:'))].append(i)
    pairs=[]
    for group in available.values():
        for i,j in zip(group[::2],group[1::2]):
            if xs[i]['goal']==xs[j]['goal']:continue
            for a,b in ((i,j),(j,i)):
                h=xs[a]['history'];t=[z['action'] for z in h]
                if t!=t[::-1]:pairs.append([a,b]);break
    return pairs
if __name__=='__main__':
    print('paired',len(groups()))
    for h in ['click','type','scroll','back','open_app','long_press']:
        a='{"action":"'+h
        print(h,enc(a),[(s,enc(a+s)[len(enc(a)):]) for s in ['"}','","','" }','", "']])
    for i in range(2):
        t=create(i,'Taab','L1')['ids']
        print([tok.decode([k]) for k in t[-35:]])
    for z in ['}',',']:
        a=[k for w,k in tok.get_vocab().items() if re.match(r'^"\s*'+re.escape(z),w)]
        print(z,len(a),[tok.decode([k]) for k in a[:12]])
