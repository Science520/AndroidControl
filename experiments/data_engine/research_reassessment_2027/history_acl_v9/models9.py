"""Offline CPU checks against the real configs and tokenizers, using meta-device weights."""
from pathlib import Path
import sys,os,json
W=Path(__file__).resolve().parent
name=sys.argv[1]
if name=='gemma':sys.path.insert(0,str(W/'private/gemma_deps'))
import transformers as t,torch
from PIL import Image
assert os.environ['CUDA_VISIBLE_DEVICES']=='' and not torch.cuda.is_available()
d=W/'private/net'/name
config=t.AutoConfig.from_pretrained(d,local_files_only=True,trust_remote_code=False)
p=t.AutoProcessor.from_pretrained(d,local_files_only=True,trust_remote_code=False)
print(name,t.__version__,type(p).__name__,config.model_type,config.architectures)
model_class=getattr(t,config.architectures[0])
with torch.device('meta'):
    m=model_class(config)
targets=[k for k,_ in m.named_modules() if '.language_model.' in k and k.endswith(('.q_proj','.v_proj'))]
assert targets
print('decoder projections',len(targets),'first',targets[0])
msg=[dict(role='system',content=[dict(type='text',text='JSON')]),dict(role='user',content=[dict(type='image'),dict(type='text',text='example')])]
text=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,enable_thinking=False)
print('thinking switch changes template',text!=p.apply_chat_template(msg,tokenize=False,add_generation_prompt=True,enable_thinking=True))
sample=Image.new('RGB',(360,720))
inp=p(images=[sample],text=[text],return_tensors='pt')
n=(inp.input_ids==config.image_token_id).sum().item()
assert n>0
print('visual tokens',n,'shape',tuple(inp.pixel_values.shape),'eos',t.GenerationConfig.from_pretrained(d,local_files_only=True).eos_token_id)
print('PASS')
