import json,importlib.util,time,sys
from pathlib import Path
from PIL import Image
import torch
from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration
from common import *
O=BASE/'runs/teacher_v1';O.mkdir(parents=True,exist_ok=True);F=ROOT/'experiments/remote_a100/prospective-grounding-20261114T153500Z/frozen'
def load(name):
 spec=importlib.util.spec_from_file_location(name,F/(name+'.py'));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
parser=load('parser_v2');prompt=load('native_protocol').PROMPT;rows=list(readl(BASE/'datasets/unified_v2/pilot.jsonl'))
def is_point(r):
 a=r['action'] or {};return a.get('action_type')=='click' or a.get('action')=='TAP' or a.get('arguments',{}).get('action')=='click'
rows=[r for r in rows if is_point(r)][:8];assert rows and all(r['split'] in ['train','unassigned'] for r in rows)
reg=json.loads((BASE/'registry/encoders.json').read_text())['encoders'][0];model_path=Path(reg['path']);config={'model_revision':reg['revision'],'parser_sha256':sha(F/'parser_v2.py'),'native_prompt_sha256':sha(F/'prompt_template.txt'),'inputs':[{'source_id':r['source_id'],'image_sha256':r['screenshot']['sha256'],'instruction_sha256':digest(r['instruction'])} for r in rows],'batch_size':2,'max_new_tokens':128,'do_sample':False,'processor_pixels':[256*28*28,1280*28*28],'authority':'machine_generated_candidate_only','input_scope':'one original screenshot and exactly one source instruction; no action, source thought, tree, previous instructions or human labels','selection':'first8 source point-action records; no target coordinates used for selection'}
if (O/'config.json').exists():assert json.loads((O/'config.json').read_text())==config
else:save(O/'config.json',config)
if (O/'manifest.json').exists():
 for f in json.loads((O/'manifest.json').read_text())['files']:assert sha(O/f['path'])==f['sha256']
 raise SystemExit(0)
for f in reg['files']:assert sha(model_path/f['path'])==f['sha256']
save(O/('execution-'+str(time.time_ns())+'.json'),{'code_sha256':sha(Path(__file__)),'config_sha256':sha(O/'config.json'),'at':now()})
log('1/3 loading verified Qwen teacher; machine candidates, not evaluation or human approval');torch.manual_seed(2027);torch.set_num_threads(4);start=time.monotonic();model=Qwen2_5_VLForConditionalGeneration.from_pretrained(model_path,local_files_only=True,torch_dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa').eval();model.requires_grad_(False);proc=AutoProcessor.from_pretrained(model_path,local_files_only=True,min_pixels=256*28*28,max_pixels=1280*28*28);proc.tokenizer.padding_side='left';(O/'shards').mkdir(exist_ok=True)
for bi in range(0,len(rows),2):
 path=O/'shards'/f'batch-{bi:03}.json'
 if path.exists():
  old=json.loads(path.read_text());assert [x['source_id'] for x in old]==[r['source_id'] for r in rows[bi:bi+2]];log('Resume completed batch '+str(bi));continue
 rr=rows[bi:bi+2];ims=[Image.open(ROOT/r['screenshot']['path']).convert('RGB') for r in rr];grids=proc.image_processor(images=ims,return_tensors='pt')['image_grid_thw'].tolist();sizes=[[g[2]*14,g[1]*14] for g in grids];texts=[];prompts=[]
 for r,wh in zip(rr,sizes):
  text=prompt.format(instruction=r['instruction'],width=wh[0],height=wh[1]);prompts.append(text);texts.append(proc.apply_chat_template([{'role':'user','content':[{'type':'image'},{'type':'text','text':text}]}],tokenize=False,add_generation_prompt=True))
 batch=proc(text=texts,images=ims,padding=True,return_tensors='pt').to('cuda');assert batch['image_grid_thw'].tolist()==grids;torch.cuda.synchronize();t=time.monotonic();torch.cuda.reset_peak_memory_stats()
 with torch.inference_mode():out=model.generate(**batch,do_sample=False,num_beams=1,max_new_tokens=128,return_dict_in_generate=True,output_scores=True)
 torch.cuda.synchronize();elapsed=time.monotonic()-t;save(O/'shards'/f'generated-token-ids-{bi:03}.json',{'source_ids':[r['source_id'] for r in rr],'generated_token_ids':out.sequences[:,batch['input_ids'].shape[1]:].cpu().tolist(),'batch_latency_seconds':elapsed});raws=proc.batch_decode(out.sequences[:,batch['input_ids'].shape[1]:],skip_special_tokens=True,clean_up_tokenization_spaces=False);save(O/'shards'/f'raw-responses-{bi:03}.json',{'source_ids':[r['source_id'] for r in rr],'raw_responses':raws});prob=out.scores[0].float().softmax(-1);entropy=(-(prob*prob.clamp_min(1e-30).log()).sum(-1)).cpu().tolist();result=[]
 for r,raw,wh,g,im,ent,pr,rendered in zip(rr,raws,sizes,grids,ims,entropy,prompts,texts):
  result.append({'source_id':r['source_id'],'image_sha256':r['screenshot']['sha256'],'instruction_sha256':digest(r['instruction']),'raw_response':raw,'prompt':pr,'rendered_prompt_sha256':digest(rendered),'processed_size':wh,'original_size':list(im.size),'image_grid_thw':g,'parsed':parser.audit(raw,wh,list(im.size)),'first_token_entropy_nats':ent,'uncertainty_calibrated':False,'semantic_confidence':None,'compatibility':'not_assessed; episode-goal instructions may need additional context','authority':'machine_generated_candidate','human_approved':False,'batch_latency_seconds':elapsed,'batch_size':len(rr),'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated(),'model_revision':reg['revision']})
 save(path,result);log(f'2/3 teacher batch {bi//2+1}: {len(result)} candidates, valid{sum(x["parsed"]["output_valid"] for x in result)}, seconds{elapsed:.2f}')
allrows=[x for p in sorted((O/'shards').glob('batch-*.json')) for x in json.loads(p.read_text())];jsonl(O/'candidates.jsonl',allrows);metrics={'candidates':len(allrows),'valid':sum(r['parsed']['output_valid'] for r in allrows),'invalid':sum(not r['parsed']['output_valid'] for r in allrows),'seconds':time.monotonic()-start,'grounding_accuracy':None,'functional_accuracy':None,'human_approvals':0};save(O/'metrics.json',metrics);seal(O,{'kind':'machine_teacher_candidates_v1','config':config,'metrics':metrics});log('3/3 candidates sealed '+str(metrics))
