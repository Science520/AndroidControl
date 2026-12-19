from common4 import *
import schedule,csv
def verify_signs(strata,plans,pairs):
    # Walsh character in the history x answer coordinate, epoch bit b2.
    # A partner has the opposite phase, so the sum vanishes per update.
    n=len(strata)
    fixed=plans['fixed']
    cross=[]
    for t,(i,k) in enumerate(fixed):
        sign=(-1)**(t//(2*n)) if i in pairs else 1
        cross.append([i,('a' if k[0]=='k' else 'k')+k[1] if sign<0 else k])
    assert cross==plans['all_four']
    def chi(k):return 1 if k[0]==k[1] else -1
    for arm,plan in plans.items():
        total=collections.Counter()
        for t,(i,k) in enumerate(plan):
            if i in pairs:total[i]+=chi(k)
        assert all(abs(total[i])==(4 if arm=='fixed' else 0) for i in pairs)
        assert len(total)==3224
    for p in range(0,len(fixed),4):
        def cell(plan):return collections.Counter((strata[i],k) for i,k in plan[p:p+4])
        assert cell(fixed)==cell(cross)
    return cross
def prepare():
    strata=schedule.load()
    files=['training','train.index','dev.index','gate','N.index','N.cases','N.gold','N.groups','Nb','pairs','speed']
    hashes=read(V4/'EVAL_LOCK.json')['hashes']
    manifest={}
    for f in files:
        h=digest(B4/f)
        if 'private/'+f in hashes:assert h==hashes['private/'+f]
        manifest[f]=h
    for f,h in read(OLD/'base_hashes.json').items():
        assert digest(ROOT/f)==h
    put(W/'data.json',dict(archive=manifest,base=REV,files=read(OLD/'base_hashes.json'),history='v4 reused N',test=False),True)
    for row in csv.DictReader((W/'schedule.csv').open()):
        s=int(row['seed'])
        p,pairs=schedule.make_plans(strata,s)
        p['all_four']=verify_signs(strata,p,pairs)
        for k,v in p.items():assert row[k+'_sha256']==schedule.digest(v)
        put(Q/f'{s}.plans',dump(p),True)
    for s,size in [(501,3200),(502,3400)]:
        p,_=schedule.make_plans(strata,s)
        put(Q/f'{s}.plans',dump(dict(dev=p['fixed'][:size],tech=p['fixed'])),True)
    print('PASS Walsh schedules and archive')
if __name__=='__main__':prepare()
