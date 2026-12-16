"""Bind text, tokens, grid and pixels using the verified local processor."""
from v2 import *
from bind import proc_load
from concurrent.futures import ThreadPoolExecutor
import numpy as np,torch,io
from PIL import Image
def prepare(ph):
    assert os.environ['CUDA_VISIBLE_DEVICES']==''
    is9=nine(ph);c=cohort(ph)
    req=make(c)
    assert req==read(P/f'{c}.req')
    k=7 if c in ('B','C') else 2
    processor=proc_load(is9)
    tok=processor.tokenizer
    if is9:assert {tok.eos_token_id,tok.pad_token_id}==STOP9
    folder=P/f'pixels_{c}_{9 if is9 else 3}'
    folder.mkdir(exist_ok=True)
    torch.set_num_threads(1)
    s=system(ph)
    def one(i):
        block=req[i*k:(i+1)*k]
        assert all(v['index']==i and v['sha']==block[0]['sha'] for v in block)
        im=ROOT/block[0]['path']
        assert digest(im)==block[0]['sha']
        with Image.open(im) as orig:rgb=orig.convert('RGB')
        opts=dict(images=[rgb],return_tensors='pt')
        if is9:opts['size']={'shortest_edge':50176,'longest_edge':351232}
        messages=lambda x:[dict(role='system',content=s),dict(role='user',content=[dict(type='image'),dict(type='text',text=x['text'])])]
        texts=[processor.apply_chat_template(messages(x),tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if is9 else {})) for x in block]
        for x,t in zip(block,texts):
            assert t.count('<|image_pad|>')==1 and t.count('<|im_start|>assistant')==1 and x['text'] in t
            if is9:assert t.endswith('<think>\n\n</think>\n\n')
        v=processor(text=[texts[0]],**opts)
        grid=v['image_grid_thw'][0].tolist()
        nv=int(np.prod(grid))//processor.image_processor.merge_size**2
        image=v['pixel_values'].float().numpy()
        assert grid[0]==1 and image.shape[0]==np.prod(grid)
        f=folder/f'{i}.npy'
        if f.exists():assert np.array_equal(np.load(f,allow_pickle=False),image)
        else:
            tmp=f.with_suffix('.tmp')
            with tmp.open('wb') as h:np.save(h,image,allow_pickle=False)
            tmp.replace(f)
        visual=digest(f)
        ids=tok([t.replace('<|image_pad|>','<|image_pad|>'*nv) for t in texts],add_special_tokens=False)['input_ids']
        result=[]
        for j,(x,t,seq) in enumerate(zip(block,texts,ids,strict=True)):
            assert tok.decode(seq,skip_special_tokens=False,clean_up_tokenization_spaces=False).replace('<|image_pad|>'*nv,'<|image_pad|>')==t
            if is9:
                mm=processor.create_mm_token_type_ids([seq])[0]
                assert sum(mm)==nv and all(m==int(q==248056) for m,q in zip(mm,seq,strict=True))
            if j==0 or i%50==0 or c=='dev':
                check=v if j==0 else processor(text=[t],**opts)
                assert check['input_ids'][0].tolist()==seq and check['image_grid_thw'][0].tolist()==grid
                if is9:assert check['mm_token_type_ids'][0].tolist()==mm
            result.append(dict(id=x['id'],index=i,arm=x['arm'],native=False,sha=x['sha'],text_hash=sha(x['text']),prefix=sha(t),ids=seq,tokens=len(seq),grid=grid,visual=visual,cache=str(f.relative_to(ROOT))))
        return result
    out=[];counts=collections.Counter();matched=[];lengths=[]
    with ThreadPoolExecutor(5) as pool:
        for i,block in enumerate(pool.map(one,range(len(req)//k))):
            if i%100==0:log(ph,i,'bound')
            out.extend(block)
            l={x['arm']:x['tokens'] for x in block}
            ids={x['arm']:x['ids'] for x in block}
            lengths.append(list(l.values()))
            if c=='C':
                ok=True
                for a in ['H','T']:
                    for alias in ['event','kind']:
                        b=a+'_'+alias
                        same=l[a]==l[b]
                        counts[b+'_equal']+=int(same)
                        ok &= same
                        assert ids[a]!=ids[b]
                        if same:counts[b+'_changed_token_positions']+=sum(x!=y for x,y in zip(ids[a],ids[b]))
                matched.append(ok)
            elif c=='B':
                counts['status_equal']+=int(l['U2']==l['R2'])
                matched.append(all(ids[a]!=ids[a+'R'] and l[a]==l[a+'R'] for a in ['H','T']))
            else:
                assert len(set(l.values()))==1 and sum(x!=y for x,y in zip(*ids.values()))==1
                counts[block[1]['arm']+'_equal']+=1
    if ph in ('dev1','B3'):
        old=[v for v in read(J/('dev.bound' if ph=='dev1' else 'B3.bound')) if not v['native']]
        for x,y in zip(out,old,strict=True):
            assert all(x[q]==y[q] for q in ('id','prefix','sha','ids','grid','visual','text_hash'))
    put(P/f'{ph}.bound',out,True)
    put(P/f'{ph}.mask',matched,True)
    l=np.array(lengths)
    report=dict(phase=ph,n=len(l),counts=dict(counts),sensitivity=sum(matched),mean=l.mean(0).tolist(),min=l.min(0).tolist(),max=l.max(0).tolist(),
        order=list(C_ARMS if c=='C' else ARMS if c=='B' else ['U2','flag']),binding=digest(P/f'{ph}.bound'),mask=digest(P/f'{ph}.mask'),system=sha(s))
    put(F/f'{ph}_tokens.json',report,True);log(ph,'PASS',report)
if __name__=='__main__':
    for ph in sys.argv[1:]:prepare(ph)
