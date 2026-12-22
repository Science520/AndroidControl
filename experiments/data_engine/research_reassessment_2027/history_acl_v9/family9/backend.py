"""Native HF processors, decoder-only adapters, explicit normalized coordinates."""
from pathlib import Path
import sys,os,math,json
W=Path(__file__).resolve().parents[1]
K=W.parent/'history_acl_v8/private'
F=W.parent/'history_acl_v5/private'
MODELS={'s':K/'smol','g':W/'private/net/glm','e':W/'private/net/gemma','t':F/'net/tars'}
sys.path.insert(0,str(W))
from geometry9 import Frame,Image

class Backend:
    def __init__(self,key,device='cpu',adapter=None):
        if device!='cpu':assert os.environ.get('GUI_GPU_LEASE_JOB') and os.environ.get('GUI_GPU_LEASE')
        if key=='e':sys.path.insert(0,str(W/'private/gemma_deps'))
        if key in 'ge':sys.path.insert(0,str(F/'peft9'))
        if key=='s':sys.path.insert(0,str(K/'ddeps'))
        import transformers as hf,torch
        from peft import LoraConfig,get_peft_model,PeftModel
        if device=='cpu':assert not torch.cuda.is_available()
        self.key=key
        self.device=device
        d=MODELS[key]
        opts=dict(local_files_only=True,trust_remote_code=False)
        p=hf.AutoProcessor.from_pretrained(d,**opts,**(dict(min_pixels=50176,max_pixels=351232) if key=='t' else {}))
        if key=='s':
            p.do_image_splitting=p.image_processor.do_image_splitting=True
            p.image_size=p.image_processor.size={'longest_edge':768}
        conf=hf.AutoConfig.from_pretrained(d,**opts)
        cls=getattr(hf,conf.architectures[0])
        dtype={'dtype' if key in 'ge' else 'torch_dtype':torch.bfloat16}
        base=cls.from_pretrained(d,**opts,**dtype,attn_implementation='sdpa',device_map={'':device})
        end=base.generation_config.eos_token_id
        self.ends=[end] if isinstance(end,int) else end
        self.stop=dict(s=49279,t=151645,g=151336,e=106)[key]
        if key=='g':
            self.stop=p.tokenizer.convert_tokens_to_ids('<|user|>')
        assert self.stop in self.ends
        self.p=p
        self.pad=p.tokenizer.pad_token_id
        assert self.pad is not None
        path=dict(s=r'.*text_model[.].*[.](q_proj|v_proj)',t=['q_proj','v_proj'],
                  g=r'.*language_model[.].*[.](q_proj|v_proj)',e=r'.*language_model[.].*[.](q_proj|v_proj)')[key]
        if adapter is None:
            self.model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=path,task_type='CAUSAL_LM'))
            assert all('vision' not in k and 'visual' not in k for k,v in self.model.named_parameters() if v.requires_grad)
            self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
            self.model.train()
        else:self.model=PeftModel.from_pretrained(base,adapter,is_trainable=False)
        self.p.tokenizer.padding_side='left'

    def image(self,img):
        if self.key=='s':return Frame.fit(img.size).render(img)
        if self.key=='g':img.thumbnail((444,784) if img.height>=img.width else (784,444),Image.Resampling.LANCZOS)
        return img
    def messages(self,text):
        from common4 import SYSTEM
        system=SYSTEM if self.key in 'gt' else [dict(type='text',text=SYSTEM)]
        msg=[dict(role='system',content=system),dict(role='user',content=[dict(type='image'),dict(type='text',text=text)])]
        return self.p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if self.key=='e' else {}))
    def tensors(self,items,training):
        import torch
        texts=[self.messages(x[0]) for x in items]
        pics=[self.image(x[1]) for x in items]
        if self.key in 'se':pics=[[im] for im in pics]
        kwargs=dict(images=pics,text=texts,return_tensors='pt',padding=True)
        if self.key in 'ge':kwargs['add_special_tokens']=False
        batch=dict(self.p(**kwargs))
        if self.key=='s':batch.pop('pixel_attention_mask',None)
        batch={k:v.to(self.device,dtype=torch.bfloat16 if torch.is_floating_point(v) else v.dtype) for k,v in batch.items()}
        width=batch['input_ids'].shape[-1]
        assert width+96<=2048
        if training:
            labels=[]
            for _,_,target in items:
                ids=self.p.tokenizer.encode((' ' if self.key=='s' else '')+target,add_special_tokens=False)
                assert not set(ids)&set(self.ends)
                labels.append(ids+[self.stop])
            size=max(map(len,labels))
            assert width+size<=2048
            for k in ['input_ids','attention_mask','mm_token_type_ids','token_type_ids']:
                if k not in batch:continue
                extension=[]
                for lab in labels:
                    a=lab if k=='input_ids' else [int(k=='attention_mask')]*len(lab)
                    extension.append(a+[self.pad if k=='input_ids' else 0]*(size-len(a)))
                batch[k]=torch.cat([batch[k],batch[k].new_tensor(extension)],dim=1)
            return batch,width,labels
        return batch

    def loss(self,items):
        import torch
        batch,width,labs=self.tensors(items,True)
        logits=self.model(**batch,use_cache=False).logits
        return torch.stack([torch.nn.functional.cross_entropy(logits[i,width-1:width-1+len(lab)].float(),
                  torch.tensor(lab,device=self.device)) for i,lab in enumerate(labs)]).mean()

if __name__=='__main__':
    assert os.environ['CUDA_VISIBLE_DEVICES']==''
    backend=Backend(sys.argv[1])
    import torch
    torch.set_num_threads(4)
    ex=[('test',Image.new('RGB',(360,720),'white'),'{"action":"home"}'),
        ('test two',Image.new('RGB',(384,768),'blue'),'{"kind":"click","x":0.5,"y":0.5}')]
    pack=backend.tensors(ex,False)
    print(backend.key,'stop ids',backend.ends,'target stop',backend.stop,{k:tuple(v.shape) for k,v in pack.items()})
    z=backend.loss(ex)
    assert torch.isfinite(z)
    z.backward()
    assert any(v.grad is not None and v.grad.norm()>0 for v in backend.model.parameters())
    print('synthetic CPU adapter backward pass verified',backend.key)
