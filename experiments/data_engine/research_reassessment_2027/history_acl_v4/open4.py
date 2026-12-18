from score4 import *
from flow4 import stop
def open_family():
    el=read(W/'EVAL_LOCK.json')
    assert not stop.exists() and all((hashlib.sha256(b''.join((W/f).read_bytes().splitlines(keepends=True)[:-1])).hexdigest() if f=='DECISIONS.jsonl' else digest(W/f))==h for f,h in el['hashes'].items())
    assert el['reference']==digest(V/'private/E.gold')
    jobs=[]
    for f,c in el['order']:
        d=Q/f'{f}{c}-1'
        assert read(d/'audit.json')['verified'] and read(d/'audit.json')['success']
        ins=read(Q/f)
        assert len({(x['i'],x['cell'],x['donor']) for x in ins})==len(ins)
        tasks=read(d/'launch.json')['tasks']
        assert len(tasks)==3
        for j,t in sorted(tasks.items()):
            assert t['c']==c and t['inference']==f and t['r']==len(ins)
            assert read(d/j/'generation.json')['r']==len(ins)
            assert all(sha(dump(x))==r[0] for x,r in zip(ins,records4(d/j/'outputs'),strict=True))
            jobs.append((f,c,d/j,t['seed']))
    print('all input IDs checked',len(jobs))
    tok,ends=tokenizer();sets={};metrics={}
    for f,c,p,s in jobs:
        g='E' if f=='Eb' else 'N'
        gold=read((V/'private' if g=='E' else Q)/(g+'.gold'))
        xs=read(Q/(g+'.cases'))
        assert set(gold)=={x['source_id'] for x in xs}
        m=scored(p,f,xs,gold,tok,ends)
        name=p.name+'.metrics'
        put(Q/name,m,True);metrics[name]=digest(Q/name)
        sets.setdefault(f,{}).setdefault(c,[]).append(name)
        log('scored',name,len(m))
    if el['passes']:
        seq=[]
        for a,b in zip(sets['Nb'][50],sets['matched'][50],strict=True):
            f=a+'.plus'
            put(Q/f,read(Q/a)+read(Q/b),True);metrics[f]=digest(Q/f);seq.append(f)
        sets['matched'][50]=seq
    put(Q/'complete.json',dict(sets=sets,metrics=metrics),True)
if __name__=='__main__':open_family()
