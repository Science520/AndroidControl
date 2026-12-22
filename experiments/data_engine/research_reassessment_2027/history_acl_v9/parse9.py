"""Private scoring after a successful, fully returned lease."""
from score9 import *
from render9 import CELLS
from independent9 import assess
from corrections9 import score as strict
from transformers import AutoTokenizer
K=W.parent/'history_acl_v8/private'
def process(paths):
    db={'dev':([x for _,x in dev()],read(V.parent/'history_format_v2/private/C.gold'))}
    for key,folder in [('Q',K),('Q2',Q)]:
        db[key]=read(folder/(key+'.cases')),read(folder/(key+'.gold'))
    toks={}
    for name in paths:
        d=Q/name
        assert read(d/'audit.json')['success']
        for job,t in read(d/'launch.json')['tasks'].items():
            dest=d/job
            if not t['r']:continue
            smol=t['worker']=='oldsmol9.py'
            if smol not in toks:
                toks[smol]=AutoTokenizer.from_pretrained(K/'smol' if smol else BASE,local_files_only=True)
            tok=toks[smol]
            ends={49279} if smol else {151643,151645}
            rows=[]
            for x,(sig,ids,text) in zip(read(Path(t['inference'])),records4(dest/'outputs'),strict=True):
                assert sig==sha(dump(x)) and 0<len(ids)<=96 and not ends.intersection(ids[:-1])
                assert tok.decode(ids,skip_special_tokens=True)==text
                cap=ids[-1] not in ends
                assert not cap or len(ids)==96
                panel,c,i=x['folder'],x['cell'],x['i']
                u=db[panel][0][i]
                assert u['sha']==x['sha']
                y=db[panel][1][u['source_id']]
                o=CELLS[c.removeprefix('g')][2]
                if c in ('C1','C2'):
                    z=renamed(text,o,y,cap)
                else:
                    z=measure(text,o,y,cap)
                    chk=assess(text,o,y,not cap)
                    assert all(z[k]==v for k,v in chk.items() if k!='click')
                    orig,filtered,missing,extra=strict(text,KEYS[o],y,not cap)
                    assert (orig,missing,extra)==(z['Y'],z['M'],z['extra'])
                    z.update(filtered=filtered)
                z.update(panel=panel,cell=c,i=i,click=int(y['action']=='click'),shown=int(z['decl'] in {r['action'] for r in u['history']}),tokens=len(ids))
                rows.append(z)
            assert len(rows)==t['r']
            put(dest/'scores',dump(rows),True)
            log('checked',job,len(rows))
if __name__=='__main__':process(sys.argv[1:])
