"""CPU-only rendering. Bind input IDs, image grid, source files and wrappers before generation."""
from design import *
import numpy as np
import torch
from transformers import AutoProcessor
from PIL import Image
from importlib.metadata import version
from concurrent.futures import ThreadPoolExecutor
def proc_load(nine):
    if not nine:
        assert all(version(k)==v for k,v in get(H/'compatibility.json')['packages'].items())
    return AutoProcessor.from_pretrained(BASE9 if nine else BASE,local_files_only=True,**({} if nine else PIXELS))
def render(p,t,nine,native=False):
    msg=[dict(role='system',content=NATIVE if native else T.SYSTEM),dict(role='user',content=[dict(type='image'),dict(type='text',text=t)])]
    text=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,**(dict(enable_thinking=False) if nine else {}))
    assert text.count('<|image_pad|>')==1 and text.count('<|im_start|>assistant')==1 and t in text
    if nine: assert text.endswith('<think>\n\n</think>\n\n') or text.endswith('<|im_start|>assistant\n')
    return text
def bind(ph):
    nine=ph in ('dev','B9')
    c=ph[0] if ph!='dev' else ph
    p=proc_load(nine)
    torch.set_num_threads(1)
    req=get(J/f'{c}.req')
    assert req==requests(c)
    k=2 if ph=='dev' else 7
    folder=J/f'cache_{ph}'
    folder.mkdir(exist_ok=True)
    def prepare(i):
        z=req[i*k:(i+1)*k]
        assert len({(x['sha'],x['path']) for x in z})==1
        path=ROOT/z[0]['path']
        assert digest(path)==z[0]['sha']
        with Image.open(path) as im:
            rgb=im.convert('RGB')
        result=[]
        for native in ([False,True] if ph=='dev' else [False]):
            texts=[render(p,x['text'],nine,native) for x in z]
            args=dict(images=[rgb],return_tensors='pt')
            if nine:args['size']={'shortest_edge':50176,'longest_edge':351232}
            b=p(text=[texts[0]],**args)
            grid=b['image_grid_thw'].tolist()[0]
            visual=b['pixel_values'].float().contiguous().numpy()
            assert grid[0]==1 and visual.shape[0]==np.prod(grid)
            cached=folder/f'{i}.npy'
            if not native:
                if cached.exists():assert np.array_equal(visual,np.load(cached,allow_pickle=False))
                else:
                    with cached.open('xb') as f:np.save(f,visual,allow_pickle=False)
            else:assert np.array_equal(visual,np.load(cached,allow_pickle=False))
            visual_hash=digest(cached)
            nv=int(np.prod(grid))//(p.image_processor.merge_size**2)
            tokenized=p.tokenizer([t.replace('<|image_pad|>','<|image_pad|>'*nv) for t in texts],add_special_tokens=False)['input_ids']
            assert tokenized[0]==b['input_ids'][0].tolist()
            if i%100==0:
                for t,ids in zip(texts,tokenized):
                    assert ids==p(text=[t],**args)['input_ids'][0].tolist()
            for x,t,ids in zip(z,texts,tokenized):
                result.append(dict(id=x['id'],native=native,index=i,sha=x['sha'],text_hash=sha(x['text']),prefix=sha(t),
                    ids=ids,grid=grid,visual=visual_hash,original=rgb.size,tokens=len(ids)))
        return result
    lens=[]; allrows=[]; counts=collections.Counter()
    with ThreadPoolExecutor(max_workers=6) as ex:
        for i,g in enumerate(ex.map(prepare,range(len(req)//k))):
            if i%100==0: log(ph,i,'bound')
            allrows.extend(g)
            l=[v['tokens'] for v in g]
            lens.append(l)
            if ph!='dev':
                for a,b,key0 in [(1,2,'status'),(3,5,'H'),(4,6,'T')]:
                    counts[key0+'_equal_length']+=l[a]==l[b]
                    counts[key0+'_unchanged']+=g[a]['ids']==g[b]['ids']
                counts['common']+=all(l[a]==l[b] and g[a]['ids']!=g[b]['ids'] for a,b in [(3,5),(4,6)])
            else:
                counts['status_equal_length']+=l[0]==l[1]
                counts['native_equal_length']+=l[2]==l[3]
    save(J/f'{ph}.bound',allrows)
    l=np.array(lens)
    save(N/f'{ph}_tokens.json',dict(counts=counts,order=ARMS if k==7 else ['U2','flag','native_U2','native_flag'],
        min=l.min(0).tolist(),max=l.max(0).tolist(),mean=l.mean(0).tolist(),binding=digest(J/f'{ph}.bound'),
        n=len(l),grid_counts=dict(collections.Counter(str(v['grid']) for v in allrows))))
    log(ph,len(allrows),counts)
if __name__=='__main__':
    assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
    for ph in sys.argv[1:]:bind(ph)
