"""Frozen, inference only. v5 job arguments are adapter index or base."""
import json,hashlib,os,time,sys
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parents[1]/'stage3/dose_response'))
import ctx_common as C
def render(row,cell):
 fields,_,fn=C.CELLS[cell]
 return fn({k:row[k] for k in fields},None)
def main():
 import torch
 from PIL import Image
 from transformers import Qwen2_5_VLForConditionalGeneration,AutoProcessor
 from peft import PeftModel
 import train_masked as T
 assert os.environ.get('GUI_GPU_LEASE') and os.environ.get('GUI_GPU_LEASE_JOB') and torch.cuda.device_count()==1
 job=sys.argv[1]
 seal=json.loads((p/'seal.json').read_text())
 for path,digest in seal.items():assert T.sha(T.ROOT/path)==digest
 m=json.load((p/'manifest.json').open())
 assert T.sha(p/'cases.jsonl')==m['files']['cases']
 torch.manual_seed(0);torch.set_num_threads(2)
 proc=AutoProcessor.from_pretrained(T.MODEL,local_files_only=True,min_pixels=64*28*28,max_pixels=448*28*28)
 model=Qwen2_5_VLForConditionalGeneration.from_pretrained(T.MODEL,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'})
 if job!='base':
  rel=list(m['adapters'])[int(job)];cp=T.ROOT/rel
  assert T.sha(cp/'adapter_model.safetensors')==m['adapters'][rel]
  assert T.sha(cp/'adapter_config.json')==json.load((cp/'manifest.json').open())['files']['adapter_config.json']
  model=PeftModel.from_pretrained(model,cp,is_trainable=False)
  cell=m['native'][int(job)//3]
  system=T.SYSTEM
 else:
  cell='I4'
  system='Identify the next action and each required value. For each give the observed source or mark it missing or conflicting. Return JSON only.'
 model.eval()
 dest=p/'runs'/job;dest.mkdir(parents=True,exist_ok=True)
 with torch.inference_mode():
  for i,line in enumerate((p/'cases.jsonl').open()):
   row=json.loads(line);end=dest/f'{i:04d}.pt'
   if end.exists():continue
   text=render(row,cell)
   if job=='base':text=text.removesuffix(C.TAIL)+'Which arguments are needed and supported?'
   messages=[dict(role='system',content=system),dict(role='user',content=[dict(type='image'),dict(type='text',text=text)])]
   prompt=proc.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
   image=T.ROOT/row['screenshot'];assert T.sha(image)==row['screenshot_sha256']
   inputs=proc(text=[prompt],images=[Image.open(image).convert('RGB')],return_tensors='pt').to('cuda')
   torch.cuda.synchronize();t=time.monotonic()
   out=model.generate(**inputs,max_new_tokens=96,do_sample=False,use_cache=True,return_dict_in_generate=True,output_logits=True,output_hidden_states=True)
   torch.cuda.synchronize();elapsed=time.monotonic()-t
   ids=out.sequences[:,inputs.input_ids.size(1):].cpu()
   rec=dict(key=row['key'],variant=row['variant'],job=job,prompt=prompt,seconds=elapsed,raw=proc.batch_decode(ids,skip_special_tokens=True)[0],tokens=ids,logits=torch.cat(out.logits).cpu(),hidden=torch.cat([x[-1][:,-1,:] for x in out.hidden_states]).cpu())
   tmp=end.with_suffix('.partial');torch.save(rec,tmp);tmp.rename(end)
   del out,rec
   if (i+1)%25==0:print(time.ctime(),job,i+1,flush=True)
if __name__=='__main__':main()
