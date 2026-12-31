"""No labels. Verify an entire model's native suffixes and seal its complete run."""
from grid import *
def verify(m):
    assert not os.environ.get('CUDA_VISIBLE_DEVICES')
    setup(m)
    from transformers import AutoProcessor
    from common4 import PIXELS
    from render9 import cut_tokens
    p=AutoProcessor.from_pretrained(MODELS[m],local_files_only=True,trust_remote_code=False,**(PIXELS if m in 'qt' else {}))
    cfg=read(D/'freeze2.json');ends=set(cfg['stops'][m]);tables=read(D/'models')
    assert digest(D/(m+'.inputs'))==cfg['inputs'][m+'.inputs']
    plan=plans(m,read(D/(m+'.inputs'))['panels'],'production')
    assert sha(dump(plan))==cfg['schedule'][m]['production']
    files={};pairs=set()
    for s in seeds(m):
        uuids=set()
        for name,arm,j,h in expected(m,s,plan,'production'):
            f=D/'production'/(m+str(s))/(name+'.json');z=read(f);b=plan[j]
            job=D/'attempts'/z['attempt']
            launch=read(job/'intent.json')
            t=read(job/'task.json');assert digest(job/'task.json')==launch['task']
            uuids.add(launch['card']['uuid'])
            assert s in t['seeds'] and t['model']==m and t['config']==digest(D/'freeze2.json')
            assert z['sig']==sha(dump([t['config'],name,arm,h,b,tables[m+str(s)+arm]['weight']]))
            assert [z[k] for k in ['arm','seed','model','panel','block','cell','width']]==[arm,s,m,b['panel'],b['block'],h,b['width']]
            assert z['hash']==sha(dump(z['rows'])) and [v['i'] for v in z['rows']]==b['ix']
            assert not f.stat().st_mode&0o377
            for v in z['rows']:
                ids=v['ids'];cap=ids[-1] not in ends
                assert cut_tokens(ids,ends,p.tokenizer.pad_token_id)==ids and v['cap']==cap
                text=p.tokenizer.decode(ids,skip_special_tokens=True) if m=='q' else p.tokenizer.decode(ids if cap else ids[:-1],skip_special_tokens=False,clean_up_tokenization_spaces=False)
                assert text==v['text']
                k=(s,arm,b['panel'],h,v['i'])
                assert k not in pairs;pairs.add(k)
            files[str(f.relative_to(D))]=digest(f)
        assert len(uuids)==1
    assert len(pairs)==cfg['expected'][m]
    assert set(files)=={str(f.relative_to(D)) for f in (D/'production').glob(m+'*/*.json')}
    put(D/(m+'.sealed'),files)
    log('verified native suffixes',m,len(pairs),len(files))
if __name__=='__main__':verify(sys.argv[1])
