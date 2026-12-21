"""CPU-only architecture smoke check with randomly initialized miniature layers."""
from smol8 import *
from transformers import SmolVLMForConditionalGeneration,AutoConfig
from peft import LoraConfig,get_peft_model
from PIL import Image
import torch
assert not torch.cuda.is_available()
torch.manual_seed(5)
torch.set_num_threads(1)
conf=AutoConfig.from_pretrained(SM,local_files_only=True)
for config in [conf.vision_config,conf.text_config]:
    config.hidden_size=64
    config.intermediate_size=128
    config.num_hidden_layers=2
    config.num_attention_heads=2
    config.num_key_value_heads=2
    config.head_dim=32
conf._attn_implementation='sdpa'
model=SmolVLMForConditionalGeneration(conf).to(dtype=torch.bfloat16)
model.generation_config.eos_token_id=49279
model.generation_config.pad_token_id=2
model=get_peft_model(model,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=r'.*text_model[.].*[.](q_proj|v_proj)',task_type='CAUSAL_LM'))
assert sum('lora_A' in k for k,_ in model.named_parameters())==4
model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
model.train()
p=processor()
inp=p(text=frame(p,'test'),images=[Image.new('RGB',(384,768),'blue')],return_tensors='pt')
del inp['pixel_attention_mask']
inp["pixel_values"]=inp["pixel_values"].to(torch.bfloat16)
out=model(**inp,use_cache=False).logits
out[0,-1,:4].sum().backward()
assert any(v.grad is not None and v.grad.norm()>0 for v in model.parameters())
model.gradient_checkpointing_disable();model.eval()
with torch.inference_mode():model.generate(**inp,max_new_tokens=2,pad_token_id=2,do_sample=False,use_cache=True)
print('synthetic CPU shape, gradient and generation checks passed')
