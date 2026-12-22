from smol9 import processor,frame
from render9 import *
from transformers import AutoTokenizer
K=W.parent/'history_acl_v8/private'
def prepare():
    tok=AutoTokenizer.from_pretrained(BASE,local_files_only=True)
    devs=[x for _,x in dev()]
    q=read(K/'Q.cases')
    q2=read(Q/'Q2.cases')
    def block(folder,xs,cells):
        idx=read((K if folder=='Q' else B4 if folder=='dev' else Q)/(folder+'.index'))
        for i,x in enumerate(xs):
            z=idx[i]
            assert z['source']==sha(x['source_id']) and z['sha']==x['sha']
            for c in cells:
                txt=eval9(x,c,z['frame'])
                ids=tok.encode(txt,add_special_tokens=False)
                assert tok.decode(ids,clean_up_tokenization_spaces=False)==txt and len(ids)+96<=2048
                yield dict(i=i,cell=c,folder=folder,grid=z['grid'],sha=z['sha'],pixels=z['pixels'],text=sha(txt),ids=ids)
    diag=list(block('Q',q,NEW))
    grammar=[dict(x,cell='g'+x['cell']) for x in block('Q',q,CORE[2:])]
    s2=list(block('Q2',q2,CORE+['XT','Ts']))+list(block('dev',devs[:16],DEV))
    assert (len(diag),len(grammar),len(s2))==(2280,1995,4432)
    for key,data in [('a',diag),('af',diag+grammar),('b',s2)]:
        path=Q/(key+'.eval')
        if path.exists():assert read(path)==data
        else:put(path,dump(data),True)
        log('prepared',key,len(data))
    from smol9 import processor,frame
    from PIL import Image
    p=processor()
    ids=p(text=frame(p,'PLACE'),images=[Image.new('RGB',(384,768),'blue')],return_tensors='np').input_ids[0]
    template=p.tokenizer.decode(ids,clean_up_tokenization_spaces=False)
    old=read(K/'smol_cache/gate')
    meta={u['i']:u for u in old}
    out=[]
    for i,x in enumerate(devs):
        assert meta[i]['sha']==x['sha']
        for c in ('Q3','Q4','Q5'):
            text=template.replace('PLACE',present(x,c))
            ids=p.tokenizer.encode(text,add_special_tokens=False)
            assert ids.count(49190)==243 and len(ids)+96<=2048 and p.tokenizer.decode(ids,clean_up_tokenization_spaces=False)==text
            out.append(dict(meta[i],cell=c,ids=ids))
    assert len(out)==600
    put(Q/'smol.eval',dump(out),True)
    log('old Smol pilots ready')
if __name__=='__main__':prepare()
