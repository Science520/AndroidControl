"""Offline checks on installed backends and local processor assets. No pretrained weight loads."""
import os,sys,json
from pathlib import Path
assert os.environ['CUDA_VISIBLE_DEVICES']=='' and os.environ['HF_HUB_OFFLINE']=='1'
W=Path(__file__).resolve().parent
P=W.parent
K=P/'history_acl_v8'
sys.path.insert(0,str(K/'private/ddeps'))
import transformers as hf
from transformers.models.auto.configuration_auto import CONFIG_MAPPING
from geometry9 import Frame,Image
from math import dist

def architectures():
    print('transformers',hf.__version__)
    for key in ['glm4v','gemma4','qwen2_5_vl','smolvlm']:
        print(key,'config registered',key in CONFIG_MAPPING)
    import torch
    assert not torch.cuda.is_available()
    with torch.device('meta'):
        m=hf.Glm4vForConditionalGeneration(hf.Glm4vConfig())
    n=sum(k.endswith(('.q_proj','.v_proj')) and '.language_model.' in k for k,_ in m.named_modules())
    assert n==2*m.config.text_config.num_hidden_layers>0
    print('GLM default meta model, decoder projections',n,'real checkpoint untested')

def processors():
    for name,path in [('tars',P/'history_acl_v5/private/net/tars'),('smol',K/'private/smol')]:
        conf=hf.AutoConfig.from_pretrained(path,local_files_only=True,trust_remote_code=False)
        proc=hf.AutoProcessor.from_pretrained(path,local_files_only=True,trust_remote_code=False,**(dict(min_pixels=50176,max_pixels=351232) if name=='tars' else {}))
        if name=='smol':
            proc.do_image_splitting=proc.image_processor.do_image_splitting=True
            proc.image_size=proc.image_processor.size={'longest_edge':768}
        tok=proc.tokenizer
        assert tok.eos_token_id=={'smol':49279,'tars':151645}[name]
        msg=[dict(role='user',content=[dict(type='image'),dict(type='text',text='test')])]
        text=proc.apply_chat_template(msg,add_generation_prompt=True,tokenize=False)
        for size in [(1080,2400),(2400,1080),(1080,1920),(768,768),(135,301)]:
            f=Frame.fit(size)
            image=Image.new('RGB',size,'white')
            for xy in [(0,0),(1,1),(.64,.19),(.5,.5)]:
                assert dist(f.point(*f.point(*xy),inverse=True),xy)<1e-12
            if f.left or f.top:
                assert f.point(0,0,inverse=True) is None
            if name=='tars' and size!=(1080,2400):continue
            inp=proc(text=text,images=[f.render(image) if name=='smol' else image],return_tensors='np')
            n=int((inp.input_ids==conf.image_token_id).sum())
            if name=='smol':
                assert n==243 and inp.pixel_values.shape==(1,3,3,384,384)
            else:assert 30<=n<=460
        print(name,conf.model_type,'template and synthetic pixels passed, final image tokens',n)
    sys.path.insert(0,str(K))
    from common4 import dev,ROOT
    frames=[]
    for _,row in dev():
        with Image.open(ROOT/row['path']) as im:
            frames.append(Frame.fit(im.size))
    assert len(frames)==200
    print('dev input aspect ratios changed by old resize',sum(f.content_width!=384 or f.content_height!=768 for f in frames),'of',len(frames))
    print('dev unique frames',len(set(frames)))

if __name__=='__main__':
    {'arch':architectures,'processors':processors}[sys.argv[1]]()
