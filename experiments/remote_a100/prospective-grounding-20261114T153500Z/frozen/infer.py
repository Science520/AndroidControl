import json,os,sys,time,hashlib,subprocess,fcntl,datetime
from pathlib import Path
from native_protocol import PROMPT,parse
R=Path(__file__).resolve().parent;ROOT=Path.cwd();ENV=ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z';sys.path.insert(0,str(ENV));from qwen3b_smoke_test import verify_weights,MODEL,processor
from PIL import Image

def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def save(n,x):(R/n).write_text(json.dumps(x,indent=2)+'\n')
def identity(pid):
 st=Path(f'/proc/{pid}/stat').read_text();t=st[st.rfind(')')+2:].split();return {'pid':pid,'start_ticks':t[19]}
gpu='GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b';assert os.environ['CUDA_VISIBLE_DEVICES']==gpu
lock=(ROOT/'experiments/remote_a100/gpu0_androidcontrol.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True);assert not any(x.split(',')[0].strip()==gpu for x in apps.splitlines())
before=[identity(p) for p in [35890,36028,36029]];save('training_identities_before.json',before)
save('gpu_allocation.json',{'gpu_uuid':gpu,'authorized_by':'user: exclusively allocated research resources; request native diagnostic on GPU0','scope':'this development inference only','scheduler_tools_available':False,'compute_apps_before':apps,'holder_changes':False,'pid':os.getpid(),'timestamp':datetime.datetime.now(datetime.timezone.utc).isoformat()})
print('Verify all pinned weight files before CUDA model load',flush=True);receipt=verify_weights();save('model_verification.json',receipt)
config=json.loads((R/'frozen_protocol.json').read_text());assert sha(R/'native_protocol.py')==config['parser_sha256'];manifest=json.loads((R/'development_dataset_manifest.json').read_text());assert sha(R/'model_inputs.jsonl')==manifest['model_inputs_sha256']
rows=[json.loads(x) for x in (R/'model_inputs.jsonl').read_text().splitlines()];assert len(rows)==manifest['approved_examples']
import torch
from transformers import Qwen2_5_VLForConditionalGeneration
assert torch.cuda.device_count()==1 and 'A100' in torch.cuda.get_device_name(0)
torch.manual_seed(13);torch.cuda.reset_peak_memory_stats();start=time.perf_counter();proc=processor();model=Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'}).eval();torch.cuda.synchronize();load=time.perf_counter()-start;save('processor_configuration.json',proc.image_processor.to_dict());print('Model loaded',load,flush=True)
with (R/'predictions.jsonl').open('x') as f:
 for i,row in enumerate(rows):
  torch.manual_seed(13);path=R/row['image'];assert sha(path)==row['image_sha256'];im=Image.open(path).convert('RGB');meta=proc.image_processor(images=[im],return_tensors='pt');grid=meta['image_grid_thw'][0].tolist();p=proc.image_processor.patch_size;wh=[grid[2]*p,grid[1]*p];assert wh==row['expected_processed_size'];prompt=PROMPT.format(instruction=row['instruction'],width=wh[0],height=wh[1]);text=proc.apply_chat_template([{'role':'user','content':[{'type':'image'},{'type':'text','text':prompt}]}],tokenize=False,add_generation_prompt=True);assert hashlib.sha256(text.encode()).hexdigest()==row['expected_rendered_prompt_sha256'];batch=proc(text=[text],images=[im],return_tensors='pt');assert batch['image_grid_thw'][0].tolist()==grid
  shapes={k:list(v.shape) for k,v in batch.items()};batch=batch.to('cuda:0');torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats();start=time.perf_counter()
  with torch.inference_mode():output=model.generate(**batch,do_sample=False,num_beams=1,max_new_tokens=128)
  torch.cuda.synchronize();elapsed=time.perf_counter()-start;raw=proc.batch_decode(output[:,batch['input_ids'].shape[1]:],skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
  try:json.loads(raw);json_valid=True
  except ValueError:json_valid=False
  try:parsed=parse(raw,tuple(wh),im.size);error=None
  except (ValueError,TypeError,OverflowError) as ex:parsed=None;error=type(ex).__name__+': '+str(ex)
  rec={'example_id':row['example_id'],'image_sha256':sha(path),'prompt':prompt,'rendered_prompt_sha256':hashlib.sha256(text.encode()).hexdigest(),'raw_response':raw,'json_valid':json_valid,'parsed':parsed,'parse_error':error,'original_size':list(im.size),'processed_size':wh,'image_grid_thw':grid,'tensor_shapes':shapes,'latency_seconds':elapsed,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved()};f.write(json.dumps(rec)+'\n');f.flush();print(f'{i+1}/{len(rows)} '+json.dumps({'example':row['example_id'],'raw':raw,'valid':parsed is not None,'latency':elapsed}),flush=True)
after=[identity(p) for p in [35890,36028,36029]];save('training_identities_after.json',after);assert before==after
save('execution_receipt.json',{'status':'completed','model_loaded':True,'load_seconds':load,'examples':len(rows),'gpu_name':torch.cuda.get_device_name(0),'pancancer_identity_unchanged':True,'holder_changes':False})
