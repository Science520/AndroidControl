"""Compare the cached tensors with native left-padded multimodal batch construction."""
from study import *
from formats import *
from PIL import Image
def check(m):
    setup(m)
    import torch,transformers as hf,numpy as np
    from common4 import PIXELS
    p=hf.AutoProcessor.from_pretrained(MODELS[m],local_files_only=True,trust_remote_code=False,**(PIXELS if m in 'qt' else {}))
    p.tokenizer.padding_side='left'
    cs=read(D/'cases')['A'][:8];pics=[]
    for x in cs:
        with Image.open(A/x['path']) as f:im=f.convert('RGB')
        if m=='g':im.thumbnail((444,784) if im.height>=im.width else (784,444),Image.Resampling.LANCZOS)
        pics.append([im] if m=='e' else im)
    for h in ['ON','Q4']:
        texts=[]
        for x in cs:
            sys,text=prompts(x)[h]
            system=sys if m!='e' else [dict(type='text',text=sys)]
            conv=[dict(role='system',content=system),dict(role='user',content=[dict(type='image'),dict(type='text',text=text)])]
            texts.append(p.apply_chat_template(conv,tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if m=='e' else {})))
        batch=p(images=pics,text=texts,padding=True,return_tensors='pt',**({'add_special_tokens':False} if m in 'ge' else {}))
        v=dict(batch);ids=v.pop('input_ids');mask=v.pop('attention_mask')
        for i in range(len(cs)):
            src=read(D/m/f'A{i}.json')['inputs'][h]
            n=len(src['ids']);pad=ids.shape[1]-n
            assert ids[i].tolist()==[p.tokenizer.pad_token_id]*pad+src['ids']
            assert mask[i].tolist()==[0]*pad+[1]*n
            for k,a in src['extras'].items():assert v[k][i].tolist()==[0]*pad+a
        for k in src['extras']:v.pop(k)
        for k,t in v.items():
            assert np.array_equal(np.concatenate([np.load(D/m/f'A{i}.npz')[k] for i in range(len(cs))]),t.numpy()),k
    put(D/(m+'.batch'),dict(checked=16,code=digest(__file__)))
    log(m,'batch OK')
if __name__=='__main__':check(sys.argv[1])
