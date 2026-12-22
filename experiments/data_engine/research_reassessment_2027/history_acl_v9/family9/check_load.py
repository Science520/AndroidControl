"""Check native offline load, active projection coverage and trainability on CPU."""
from pathlib import Path
import os,sys,collections,json
W=Path(__file__).resolve().parents[1]
assert os.environ['CUDA_VISIBLE_DEVICES']=='' and os.environ['HF_HUB_OFFLINE']=='1'
name=sys.argv[1]
sys.path.insert(0,str(W.parent/'history_acl_v5/private/peft9'))
if name=='gemma':sys.path.insert(0,str(W/'private/gemma_deps'))
import torch,transformers as hf
from peft import LoraConfig,get_peft_model
assert not torch.cuda.is_available()
d=W/'private/net'/name
config=hf.AutoConfig.from_pretrained(d,local_files_only=True)
weights={}
for path in sorted(d.glob('*.safetensors')):
    with path.open('rb') as f:
        n=int.from_bytes(f.read(8),'little')
        for k,v in json.loads(f.read(n)).items():
            if k!='__metadata__':weights[k]=v['shape']
cls=getattr(hf,config.architectures[0])
model,info=cls.from_pretrained(d,local_files_only=True,trust_remote_code=False,device_map='cpu',
                              dtype=torch.bfloat16,attn_implementation='sdpa',output_loading_info=True)
print(name,hf.__version__,{k:len(v) for k,v in info.items()})
for k,v in info.items():
    if v:print(k, list(v)[:2])
assert not any(info.get(k) for k in ('error_msgs','missing_keys','mismatched_keys'))
matches=[k for k,v in model.named_parameters() if '.language_model.' in k and k.endswith(('.q_proj.weight','.v_proj.weight'))]
assert all(k in weights and list(model.get_parameter(k).shape)==weights[k] for k in matches)
print('real decoder targets',len(matches))
model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,
                  target_modules=r'.*language_model[.].*[.](q_proj|v_proj)',task_type='CAUSAL_LM'))
train=[k for k,v in model.named_parameters() if v.requires_grad]
assert len(train)==2*len(matches) and all('language_model' in k and 'lora_' in k for k in train)
print('CPU loaded adapters',len(train),sum(v.numel() for v in model.parameters() if v.requires_grad))
