from common4 import *
from transformers import AutoTokenizer
tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
def encode(s):return tok.encode(s,add_special_tokens=False)
prior=W.parent/'history_acl_v5/private'
def train():
    orig=read(B4/'training');meta=read(B4/'train.index')
    data=[];xs=trainset()
    for i,(x,row,z) in enumerate(zip(xs,orig,meta,strict=True)):
        if not row:data.append(None);continue
        assert sha(x['source_id'])==z['source'] and row['pixels']==z['pixels']
        for o in 'ak':
            for h in 'ak':
                a,b=row['entries'][h+o]
                assert tok.decode(a)==z['frame'].replace('V4_PLACEHOLDER',render(x,'H'+h+o+'b'))
                pre=z['frame'].replace('V4_PLACEHOLDER',render(x,'T'+h+o+'b'))
                v=encode(pre)
                assert v+b==encode(pre+tok.decode(b)) and len(v+b)<2048
                row['entries']['T'+h+o]=[v,b]
            assert sum(p!=q for p,q in zip(row['entries']['Ta'+o][0],row['entries']['Tk'+o][0],strict=True))==len(x['history'])
        data.append(row)
    put(Q/'training',dump(data),True)
    for s in range(5101,5106):
        fixed=read(prior/f'{s}.plans')['fixed']
        assert len(fixed)==15996
        base=fixed[6000:12000]
        plans={'complete':base}
        for cond in ('match','mismatch'):
            plans[cond]=[[i,'T'+(o if cond=='match' else {'a':'k','k':'a'}[o])+o] for i,(h,o) in base]
        for p in plans.values():
            assert all(i==j and data[i]['entries'][a][1]==data[j]['entries'][b][1] for (i,a),(j,b) in zip(p,base,strict=True))
        put(Q/f'{s}.plans',dump(plans),True)
        log(s,len(base),sum(bool(xs[i]['history']) for i,k in base))
def build(name,groups):
    out=[]
    for f,cells in groups:
        p=Q if f=='R' else B4
        cases=[x for _,x in dev()] if f=='dev' else read(p/(f+'.cases'))
        for i,(x,z) in enumerate(zip(cases,read(p/(f+'.index')),strict=True)):
            assert sha(x['source_id'])==z['source'] and x['sha']==z['sha']
            for c in cells:
                text=render(x,c[:3]+'b')
                if c[3]=='p':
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
    if 'train' in sys.argv:train()
    ev=[a+h+'eb' for a in 'HT' for h in 'ake']
    gate=('dev',['D-eb','Haeb','Hkeb'])
    core=[a+h+o for a in 'HT' for h in 'ak' for o in 'ak']
    if 'N' in sys.argv:
        build('event',[gate,('N',ev)])
        build('transfer',[gate,('N',ev+[k+t for t in 'bp' for k in core])])
    if 'R' in sys.argv:build('replica',[('R',matrix())])
