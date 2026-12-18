from common4 import *
def build(name,folder,xs,groups,tok):
    index=read(Q/(folder+'.index'));out=[]
    for i,cells in groups:
        z=index[i];x=xs[i]
        assert x['sha']==z['sha'] and sha(x['source_id'])==z['source']
        for cell,donor in cells:
            text=render(x,cell,None if donor==None else xs[donor])
            full=z['frame'].replace('V4_PLACEHOLDER',text)
            ids=tok.encode(full,add_special_tokens=False)
            assert len(ids)+96<=2048 and full==tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False)
            out.append(dict(folder=folder,i=i,cell=cell,donor=donor,sha=z['sha'],pixels=z['pixels'],grid=z['grid'],ids=ids,text=sha(full)))
    assert len({(x['i'],x['cell'],x['donor']) for x in out})==len(out)
    log(name,len(out),max(len(x['ids']) for x in out))
    put(Q/name,out,True)
    return out
if __name__=='__main__':
    from bind import proc_load
    tok=proc_load(False).tokenizer
    x=[x for i,x in dev()]
    b=build('gate','dev',x,[(i,[(c,None) for c in matrix(gate=True)]) for i in range(200)],tok)
    put(Q/'speed',sorted(b,key=lambda y:-len(y['ids']))[:48],True)
    build('devcontrol','dev',x,[(i,[(z+h+'a'+t,None) for z in 'HT' for h,t in [('a','b'),('k','b'),('a','r'),('a','n')]]) for i in range(200)],tok)
    for t in 'brnp':print(t,len(tok.encode(render(x[0],'Haa'+t))))
