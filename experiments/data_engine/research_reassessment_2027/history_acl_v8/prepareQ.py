from prepare8 import *
from cacheQ import prepare
def buildq():
    cases=read(Q/'Q.cases')
    prepare('Q',cases)
    index=read(Q/'Q.index')
    block=[]
    for i,(x,z) in enumerate(zip(cases,index,strict=True)):
        assert z['source']==sha(x['source_id']) and z['sha']==x['sha']
        for c in C:
            if c=='Q10' and not possible(x):continue
            txt=z['frame'].replace('V4_PLACEHOLDER',present(x,c))
            ids=encode(txt)
            assert tok.decode(ids,clean_up_tokenization_spaces=False)==txt and len(ids)+96<=2048
            block.append(dict(i=i,cell=c,folder='Q',grid=z['grid'],sha=z['sha'],pixels=z['pixels'],text=sha(txt),ids=ids))
    assert len(block)==3365
    old=read(Q/'C')
    block.extend(x for x in old if x['folder']=='dev')
    assert len(block)==3397
    put(Q/'Cprimary',dump(block),True)
    second=[x for x in old if x['cell'] in ('Q3','Q7')]
    assert len(second)==554
    put(Q/'Cdual',dump(block+second),True)
    assert read(Q/'Cdual')[:3397]==read(Q/'Cprimary')
    for name in ['Cprimary','Cdual']:
        b=read(Q/name)
        log('locked size',name,len(b),max(len(x['ids'])for x in b))
if __name__=='__main__':buildq()
