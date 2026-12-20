"""One line of JSON in and out. The policy gets the screenshot, goal and action history only."""
import os,sys,json,time
from pathlib import Path
from common4 import BASE,SYSTEM,PIXELS,render,DECODE,Q,read,digest
from score4 import score
import torch,numpy as np
from PIL import Image
from transformers import Qwen2_5_VLForConditionalGeneration,AutoProcessor
from peft import PeftModel

def log(*args):
    print(time.strftime('%FT%TZ',time.gmtime()),*args,file=sys.stderr,flush=True)

def load(seed):
    device='cuda' if os.environ['CUDA_VISIBLE_DEVICES'] else 'cpu'
    assert __debug__ and seed in (5101,5102)
    if device=='cuda':
        assert os.environ['CUDA_VISIBLE_DEVICES'].startswith('GPU-') and torch.cuda.device_count()==1
        torch.cuda.set_per_process_memory_fraction(20*2**30/torch.cuda.get_device_properties(0).total_memory)
    adapters={}
    for j in (0,1):
        root=Q/f'sfit{j}-1'
        for name,row in read(root/'launch.json')['tasks'].items():
            if row['seed']!=seed:continue
            cp=root/name/'3999'
            manifest=read(cp/'manifest.json')
            for f in ('adapter_config.json','adapter_model.safetensors'):
                assert digest(cp/f)==manifest[f]
            assert all(g['ok'] for g in read(Q.parent/(name+'.gate.json')))
            adapters[row['c']]=cp
    assert set(adapters)=={'fixed','all_four'}
    log('loading',seed,device,adapters.keys())
    proc=AutoProcessor.from_pretrained(BASE,local_files_only=True,**PIXELS)
    base=Qwen2_5_VLForConditionalGeneration.from_pretrained(BASE,local_files_only=True,
        torch_dtype=torch.bfloat16 if device=='cuda' else torch.float32,
        attn_implementation='sdpa',device_map={'':device})
    model=PeftModel.from_pretrained(base,adapters['fixed'],adapter_name='fixed',local_files_only=True)
    model.load_adapter(adapters['all_four'],adapter_name='all_four',local_files_only=True)
    model.eval()
    return model,proc,device

@torch.inference_mode()
def predict(model,proc,device,r):
    cell=r['cell']
    assert cell in ['Haab','Hkab','Taab','Tkab'] and len(r['history'])<=3
    model.set_adapter(r['arm'])
    model.eval()
    pixels=np.load(r['frame'],allow_pickle=False)
    assert pixels.shape==(2400,1080,3) and pixels.dtype==np.uint8
    msgs=[dict(role='system',content=SYSTEM),dict(role='user',content=[
        dict(type='image'),dict(type='text',text=render(r,cell))])]
    prompt=proc.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
    x=proc(text=[prompt],images=[Image.fromarray(pixels)],return_tensors='pt').to(device)
    n=x.input_ids.shape[1]
    assert n+96<=2048 and int(x.image_grid_thw.prod())//4<=460
    ids=model.generate(**x,**DECODE,pad_token_id=proc.tokenizer.pad_token_id)[0,n:].tolist()
    raw=proc.tokenizer.decode(ids,skip_special_tokens=True)
    stop=model.generation_config.eos_token_id
    capped=ids[-1] not in (stop if isinstance(stop,list) else [stop])
    verdict=score(raw,'a',{'action':'back'},capped)['err']
    return dict(ids=ids,raw=raw,error=verdict,action=json.loads(raw) if verdict=='valid' else None)

if __name__=='__main__':
    ctx=load(int(sys.argv[1]))
    log('ready')
    for line in sys.stdin:
        request=json.loads(line)
        t=time.monotonic()
        out=predict(*ctx,request)
        log(request['arm'],request['cell'],out['error'],round(time.monotonic()-t,2))
        print(json.dumps(out),flush=True)
