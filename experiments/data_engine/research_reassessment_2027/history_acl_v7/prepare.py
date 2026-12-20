from common4 import *
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
def encode(s):return tok.encode(s,add_special_tokens=False)
prior=W.parent/'history_acl_v5/private'
from design7 import *
import random, importlib.util
def train():
    spec=importlib.util.spec_from_file_location("original",prior.parent/"schedule.py")
    orig=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(orig)
    strata=orig.load()
    data=read(Q/'training')
    for s in range(5106,5116):
        full=orig.make_plans(strata,s)[0]['fixed']
        if s<=5110:assert full==read(prior/f'{s}.plans')['fixed']
        plans=dict(parent=full[:6000],full=full,**{k:[] for k in ARMS})
        rng=random.Random(701000+s)
        choices=[0,1]*750
        rng.shuffle(choices)
        for b,match in enumerate(choices):
            keys=['aa','ak','ka','kk']
            rng.shuffle(keys)
            for (i,_),k in zip(full[6000+4*b:6004+4*b],keys,strict=True):
                assert data[i]['entries'][k][1]==data[i]['entries']['T'+k][1]
                for arm in ARMS:
                    short=arm=='type' or (arm=='mixed' and (k[0]==k[1])==match)
                    plans[arm].append([i,'T'*short+k])
        assert sum(k.startswith('T') for i,k in plans['mixed'])==3000
        put(Q/f'{s}.plans',dump(plans),True)
        log('plan',s,6000,sum(bool(strata[i][0]) for i,k in plans['complete']))
def build(name,groups):
    out=[]
    for f,cells in groups:
        p=Q if f=='R' else B4
        cases=[x for _,x in dev()] if f=='dev' else read(p/(f+'.cases'))
        for i,(x,z) in enumerate(zip(cases,read(p/(f+'.index')),strict=True)):
            assert sha(x['source_id'])==z['source'] and x['sha']==z['sha']
            if f=='dev' and i>=16:continue
            for c in cells:
                base=('H' if c[0]=='X' else c[0])+c[1:3]
                text=render(x,base+('r' if c[3] in 'rq' else 'b'))
                if c[0]=='X':
                    for j,item in enumerate(x['history']):
                        assert 'status' not in item
                        a=rename(item,c[1])
                        prefix=chr(10)+str(j+1)+'. '
                        src=prefix+T.dumps(a)+chr(10)
                        assert text.count(src)==1
                        text=text.replace(src,prefix+T.dumps(dict(a,status='ok'))+chr(10))
                if c[3] in 'pq':
                    # Only the numbered records change. Keep goal, binding, and list length fixed.
                    for j,item in enumerate(x['history']):
                        a=rename(item if c[0]=='H' else dict(action=item['action']),c[1])
                        src='\n%d. '%(j+1)+T.dumps(a)+'\n'
                        dst='\n%d. '%(j+1)+' and '.join(k+' is '+T.dumps(v) for k,v in a.items())+'.\n'
                        assert text.count(src)==1
                        text=text.replace(src,dst)
                full=z['frame'].replace('V4_PLACEHOLDER',text)
                ids=encode(full)
                assert tok.decode(ids,clean_up_tokenization_spaces=False)==full and len(ids)+96<=2048
                out.append(dict(i=i,cell=c,folder=f,grid=z['grid'],sha=z['sha'],pixels=z['pixels'],text=sha(full),ids=ids))
    assert len({(x['folder'],x['i'],x['cell']) for x in out})==len(out)
    put(Q/name,dump(out),True);log(name,len(out),max(len(u['ids']) for u in out))
if __name__=='__main__':
    train()
    for name,group in SUITES.items():
        groups=[group]
        if name in ['standard','baseline']:
            groups=[('R',CORE+X),('dev',['Heeb','Hkeb'])]
            if name=='baseline':groups.append(('R',REMIND))
        build(name,groups)
