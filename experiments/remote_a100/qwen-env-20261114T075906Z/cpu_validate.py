import os
assert os.environ.get('CUDA_VISIBLE_DEVICES')==''
from pathlib import Path
import json,hashlib,importlib.metadata,sys
import torch
assert not torch.cuda.is_initialized()
def forbidden(*a,**k): raise RuntimeError('CPU validation attempted CUDA initialization')
torch._C._cuda_init=forbidden
from transformers import AutoConfig,AutoTokenizer,Qwen2_5_VLForConditionalGeneration
from PIL import Image,ImageDraw
from qwen3b_smoke_test import HERE,MODEL,DATA,CONFIG,processor,preprocess,verify_weights
from common import dump,verify_seal,sha256
print('Stage 1: verify all model file hashes; no full model construction',flush=True)
receipt=verify_weights(); verify_seal(DATA)
config=AutoConfig.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False)
assert config.model_type=='qwen2_5_vl'
tok=AutoTokenizer.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False)
proc=processor(); assert type(proc).__name__=='Qwen2_5_VLProcessor'
print('Stage 2: prepare synthetic development-only UI, unrelated to canonical episodes',flush=True)
dev=HERE/'development'; dev.mkdir()
image=Image.new('RGB',(560,840),'white'); draw=ImageDraw.Draw(image)
draw.rectangle((30,150,250,300),fill='royalblue'); draw.text((85,210),'OPEN',fill='white',font_size=30)
draw.rectangle((310,510,530,660),fill='darkgreen'); draw.text((360,570),'SAVE',fill='white',font_size=30)
image.save(dev/'synthetic_ui.png'); image_hash=sha256(dev/'synthetic_ui.png')
(dev/'synthetic_ui.png').rename(dev/(image_hash+'.png'))
rows=[{'example_id':'synthetic-development:'+s,'input':{'raw_screenshot':image_hash+'.png','current_instruction':instruction}} for s,instruction in [('open','Click the OPEN button.'),('save','Click the SAVE button.')]]
with (dev/'model_inputs.jsonl').open('x') as f:
    for row in rows: f.write(json.dumps(row)+'\n')
# Developer-only target regions never enter model payloads.
dump(dev/'grounding.evaluator_only.json',{'synthetic-development:open':[30,150,250,300],'synthetic-development:save':[310,510,530,660]})
print('Stage 3: native CPU processor on development and original screenshot',flush=True)
_,dev_shapes=preprocess(proc,dev/(image_hash+'.png'),rows[0]['input']['current_instruction'])
first=json.loads((DATA/'model_inputs.jsonl').read_text().splitlines()[0])
batch,shapes=preprocess(proc,DATA/first['input']['raw_screenshot'],first['input']['current_instruction'])
assert all(v.device.type=='cpu' for v in batch.values()) and not torch.cuda.is_initialized()
fds=[]
for p in Path('/proc/self/fd').iterdir():
    try:
        dest=str(p.resolve())
        if dest.startswith('/dev/nvidia'): fds.append(dest)
    except OSError: pass
assert not fds
versions={p:importlib.metadata.version(p) for p in ['torch','torchvision','transformers','accelerate','qwen-vl-utils','Pillow','numpy']}
result={'status':'passed','python':sys.version,'versions':versions,'config_class':type(config).__name__,'model_class_imported':Qwen2_5_VLForConditionalGeneration.__name__,'full_model_loaded':False,'tokenizer_class':type(tok).__name__,'processor_class':type(proc).__name__,'processor_config':proc.to_dict(),'image_processor_config':proc.image_processor.to_dict(),'screenshot_preprocessing':shapes,'development_preprocessing':dev_shapes,'cuda_initialized':torch.cuda.is_initialized(),'nvidia_device_fds':fds,'model_revision':receipt['revision'],'verified_files':len(receipt['files']),'inference_config':CONFIG}
dump(HERE/'cpu_validation.json',result)
(HERE/'fixed_prompt.txt').write_text(__import__('runtime').PROMPT)
import yaml
(HERE/'model_config.yaml').write_text(yaml.safe_dump(CONFIG))
print('CPU validation passed: config/tokenizer/native processor, file hashes, CPU tensor shapes; CUDA not initialized',flush=True)
