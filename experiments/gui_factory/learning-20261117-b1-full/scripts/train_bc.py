"""Bounded B1: frozen Qwen base + PEFT LoRA, assistant-only action loss.
No evaluator labels, source action or tree enters the user/model prompt.
"""
import argparse,collections,hashlib,json,math,os,pathlib,random,time
import numpy as np
import torch
from PIL import Image
from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration,get_linear_schedule_with_warmup
from peft import LoraConfig,get_peft_model
from peft.utils.save_and_load import load_peft_weights,set_peft_model_state_dict
OUT=pathlib.Path(__file__).resolve().parents[1];ROOT=OUT.parents[2]
MODEL=ROOT/'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3'
SYSTEM='You control an Android device. Given one screenshot and one task instruction, return only one JSON action. Supported schemas: {"action":"gesture","touch":[x,y],"lift":[x,y]} with normalized coordinates from 0 to 1; {"action":"type","text":"..."}; or {"action":"back"}, {"action":"home"}, {"action":"enter"}, {"action":"complete"}, {"action":"impossible"}. A gesture represents the original touch and lift points, including taps and swipes. Do not include explanations.'
def sha(p):return hashlib.file_digest(pathlib.Path(p).open('rb'),'sha256').hexdigest()
def save(p,x):
 tmp=p.with_suffix(p.suffix+'.tmp');tmp.write_text(json.dumps(x,indent=2)+'\n');os.replace(tmp,p)
def log(s):print(time.strftime('%FT%TZ',time.gmtime()),s,flush=True)
def target(row):
 a=row['action'];t=a['action_type']
 if t==4:return {'action':'gesture','touch':[round(v,4) for v in a['yx_touch'][::-1]],'lift':[round(v,4) for v in a['yx_lift'][::-1]]}
 if t==3:return {'action':'type','text':a['type_action']}
 return {'action':{5:'back',6:'home',7:'enter',10:'complete',11:'impossible'}[t]}
def valid(x):
 if not isinstance(x,dict):return False
 t=x.get('action')
 if t=='gesture':return set(x)=={'action','touch','lift'} and all(isinstance(x[k],list) and len(x[k])==2 and all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in x[k]) for k in ['touch','lift'])
 if t=='type':return set(x)=={'action','text'} and isinstance(x['text'],str)
 return t in ('back','home','enter','complete','impossible') and set(x)=={'action'}
def strict(raw):
 def pairs(ps):
  d={}
  for k,v in ps:
   if k in d:raise ValueError('duplicate key')
   d[k]=v
  return d
 x=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda s:(_ for _ in ()).throw(ValueError(s)))
 if not valid(x):raise ValueError('invalid action schema')
 return x

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['smoke','b1'],required=True);ap.add_argument('--resume',type=pathlib.Path);args=ap.parse_args()
 assert os.environ.get('GUI_GPU_LEASE'),'GPU lease required'
 frozen=json.loads((OUT/'frozen_inputs.json').read_text())
 for name,h in frozen['files'].items():assert sha(OUT.parent/name)==h, 'frozen input/code changed: '+name
 gate=json.loads((OUT/'data/eligibility.json').read_text());assert gate['passed']
 for split,h in gate['files'].items():assert sha(OUT/f'data/eligible_{split}.jsonl')==h
 if args.mode=='b1':assert json.loads((OUT/'runs/smoke/result.json').read_text())['completed']
 dest=OUT/'runs'/args.mode;dest.mkdir(parents=True,exist_ok=bool(args.resume))
 seed=20261117;random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.cuda.manual_seed_all(seed);torch.set_num_threads(4)
 registry=json.loads((ROOT/'experiments/gui_factory/registry/encoders.json').read_text())['encoders'][0]
 for f in registry['files']:assert sha(MODEL/f['path'])==f['sha256']
 log('Pinned model hashes verified')
 train=[json.loads(l) for l in (OUT/'data/eligible_train.jsonl').read_text().splitlines()];val=[json.loads(l) for l in (OUT/'data/eligible_validation.jsonl').read_text().splitlines()]
 # Deterministic episode round-robin validation subset, fixed before predictions.
 groups=collections.defaultdict(list)
 for r in sorted(val,key=lambda r:hashlib.sha256(r['source_id'].encode()).hexdigest()):groups[r['episode_id']].append(r)
 evaluation=[]
 while groups and len(evaluation)<(4 if args.mode=='smoke' else 32):
  for ep in sorted(list(groups)):
   evaluation.append(groups[ep].pop(0))
   if not groups[ep]:del groups[ep]
   if len(evaluation)>=(4 if args.mode=='smoke' else 32):break
 steps=2 if args.mode=='smoke' else math.ceil(3*len(train)/4);accum=2 if args.mode=='smoke' else 4
 rng=random.Random(seed);schedule=[]
 while len(schedule)<steps*accum:
  indices=list(range(len(train)));rng.shuffle(indices);schedule.extend(indices)
 schedule=schedule[:(steps*accum if args.mode=='smoke' else 3*len(train))]
 conf={'mode':args.mode,'seed':seed,'steps':steps,'gradient_accumulation':accum,'batch_size':1,'learning_rate':2e-4,'optimizer':'AdamW','weight_decay':.01,'warmup_steps':4 if args.mode=='b1' else 0,'max_pixels':256*28*28,'min_pixels':64*28*28,'lora':{'r':8,'alpha':16,'dropout':0,'target_modules':['q_proj','v_proj']},'model_revision':registry['revision'],'model_files':registry['files'],'system_prompt':SYSTEM,'system_prompt_sha256':hashlib.sha256(SYSTEM.encode()).hexdigest(),'source_code_sha256':sha(__file__),'data_hashes':gate['files'],'schedule':[train[i]['source_id'] for i in schedule],'validation_ids':[r['source_id'] for r in evaluation],'selection_rule':'lowest token-weighted validation loss among every120-step and final checkpoints, tie earlier','final_test_used':False,'coordinate_adapter':'raw normalized yx -> xy, round4 max abs quantization error .00005; raw preserved','image_exposure_budget':len(schedule)}
 if args.resume:assert json.loads((dest/'config.json').read_text())==conf
 else:save(dest/'config.json',conf)
 processor=AutoProcessor.from_pretrained(MODEL,local_files_only=True,min_pixels=conf['min_pixels'],max_pixels=conf['max_pixels'])
 base=Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL,local_files_only=True,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'})
 model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=['q_proj','v_proj'],task_type='CAUSAL_LM'))
 assert all('lora_' in n for n,p in model.named_parameters() if p.requires_grad)
 model.config.use_cache=False;model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={'use_reentrant':False})
 opt=torch.optim.AdamW([p for p in model.parameters() if p.requires_grad],lr=2e-4,weight_decay=.01);sched=get_linear_schedule_with_warmup(opt,conf['warmup_steps'],steps)
 log(f'Model ready: trainable_parameters={sum(p.numel() for p in model.parameters() if p.requires_grad)}')
 def batch(r,labels=True):
  # ONLY original screenshot, exact instruction, constant action-interface prompt.
  messages=[{'role':'system','content':SYSTEM},{'role':'user','content':[{'type':'image'},{'type':'text','text':r['instruction']}]}]
  prefix=processor.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
  image=Image.open(ROOT/r['screenshot']).convert('RGB')
  pb=processor(text=[prefix],images=[image],return_tensors='pt')
  if not labels:return {k:v.to('cuda') for k,v in pb.items()}
  full=prefix+json.dumps(target(r),ensure_ascii=False,separators=(',',':'))+'<|im_end|>\n'
  b=processor(text=[full],images=[image],return_tensors='pt');n=pb['input_ids'].shape[1]
  assert torch.equal(pb['input_ids'],b['input_ids'][:,:n]),'label prefix mismatch'
  b['labels']=b['input_ids'].clone();b['labels'][:,:n]=-100
  assert b['input_ids'].shape[1]<2048 and (b['labels']!=-100).sum()>0
  return {k:v.to('cuda') for k,v in b.items()}
 def validation():
  model.eval();total=tokens=0
  with torch.no_grad():
   for r in evaluation:
    b=batch(r);n=int((b['labels']!=-100).sum());loss=model(**b).loss;total+=float(loss)*n;tokens+=n
  model.train();return total/tokens
 def generation(label):
  model.eval();results=[]
  with torch.no_grad(),(dest/f'{label}_predictions.jsonl').open('w') as f:
   for r in evaluation:
    b=batch(r,False);t=time.monotonic();ids=model.generate(**b,max_new_tokens=192,do_sample=False,use_cache=True);raw=processor.batch_decode(ids[:,b['input_ids'].shape[1]:],skip_special_tokens=True)[0];entry={'source_id':r['source_id'],'episode_id':r['episode_id'],'raw_output':raw,'latency_seconds':time.monotonic()-t}
    try:
     pred=strict(raw);truth=target(r);entry.update(valid=True,action_type_correct=pred['action']==truth['action'],parsed=pred)
     if truth['action']=='gesture' and pred['action']=='gesture':
      entry['touch_distance_normalized']=math.dist(pred['touch'],truth['touch']);entry['touch_distance_pixels']=math.dist([pred['touch'][0]*r['width'],pred['touch'][1]*r['height']],[truth['touch'][0]*r['width'],truth['touch'][1]*r['height']]);entry['lift_distance_normalized']=math.dist(pred['lift'],truth['lift'])
      entry['gesture_subtype_correct']=(math.dist(pred['touch'],pred['lift'])<=.04)==(math.dist(truth['touch'],truth['lift'])<=.04)
     if truth['action']=='type' and pred['action']=='type':entry['typed_text_exact']=pred['text']==truth['text']
    except (ValueError,TypeError,KeyError) as e:entry.update(valid=False,action_type_correct=False,error=str(e))
    f.write(json.dumps(entry,ensure_ascii=False)+'\n');f.flush();results.append(entry)
  model.train();eps=collections.defaultdict(list)
  for r in results:eps[r['episode_id']].append(r)
  return {'n':len(results),'episodes':len(eps),'invalid_rate':sum(not r['valid'] for r in results)/len(results),'action_type_accuracy':sum(r['action_type_correct'] for r in results)/len(results),'episode_macro_action_type_accuracy':sum(sum(r['action_type_correct'] for r in rs)/len(rs) for rs in eps.values())/len(eps),'conditional_mean_touch_distance':float(np.mean([r['touch_distance_normalized'] for r in results if 'touch_distance_normalized' in r])) if any('touch_distance_normalized' in r for r in results) else None,'functional_success':None,'metric_scope':'offline validation, conditional coordinate error excludes invalid/non-gesture predictions; not benchmark action matching'}
 start_step=0;best=float('inf');best_path=None;seen_tokens=0;seen_supervised=0
 if args.resume:
  checkpoint_manifest=json.loads((args.resume/'manifest.json').read_text())
  for name,h in checkpoint_manifest['files'].items():assert sha(args.resume/name)==h, 'checkpoint checksum mismatch: '+name
  state=torch.load(args.resume/'state.pt',map_location='cpu',weights_only=False);set_peft_model_state_dict(model,load_peft_weights(str(args.resume),device='cpu'));opt.load_state_dict(state['optimizer']);sched.load_state_dict(state['scheduler']);random.setstate(state['python_rng']);np.random.set_state(state['numpy_rng']);torch.set_rng_state(state['torch_rng']);torch.cuda.set_rng_state_all(state['cuda_rng']);start_step=state['step'];best=state['best'];best_path=state['best_path'];seen_tokens=state['tokens'];seen_supervised=state['supervised_tokens']
 else:
  initial=validation()
  previous=ROOT/'experiments/gui_factory/learning-20261117-v2/runs/b1'
  prior_config=json.loads((previous/'config.json').read_text());assert prior_config['validation_ids']==conf['validation_ids'] and prior_config['system_prompt_sha256']==conf['system_prompt_sha256'] and prior_config['model_files']==conf['model_files']
  import shutil
  shutil.copyfile(previous/'initial_predictions.jsonl',dest/'initial_predictions.jsonl')
  prior_initial=json.loads((previous/'initial_validation.json').read_text());save(dest/'initial_validation.json',{'loss':initial,'generation':prior_initial['generation'],'generation_provenance':'reused frozen-base predictions; no new initial generation','source_prediction_sha256':sha(previous/'initial_predictions.jsonl')});log(f'Initial validation_loss={initial:.6f}; base predictions reused with provenance')
 t0=time.monotonic();model.train();opt.zero_grad(set_to_none=True)
 with (dest/'training.jsonl').open('a') as logs:
  for step in range(start_step,steps):
   losses=[];tick=time.monotonic()
   for j in range(min(accum,len(schedule)-step*accum)):
    r=train[schedule[step*accum+j]];b=batch(r);seen_tokens+=int(b['attention_mask'].sum());seen_supervised+=int((b['labels']!=-100).sum())
    with (dest/'exposures.jsonl').open('a') as ef:ef.write(json.dumps({'optimizer_step':step+1,'microstep':j,'source_id':r['source_id'],'screenshot_sha256':r['screenshot_sha256'],'original_dimensions':[r['width'],r['height']],'image_grid_thw':b['image_grid_thw'].cpu().tolist(),'nonpadding_tokens':int(b['attention_mask'].sum()),'supervised_tokens':int((b['labels']!=-100).sum())})+'\n')
    loss=model(**b).loss
    if not torch.isfinite(loss):raise ValueError('non-finite loss')
    (loss/min(accum,len(schedule)-step*accum)).backward();losses.append(float(loss.detach()))
   norm=torch.nn.utils.clip_grad_norm_(model.parameters(),1.0);assert torch.isfinite(norm) and float(norm)>0;opt.step();sched.step();opt.zero_grad(set_to_none=True)
   result={'step':step+1,'training_loss':sum(losses)/len(losses),'gradient_norm':float(norm),'lr':sched.get_last_lr()[0],'seconds':time.monotonic()-tick,'image_exposures':min((step+1)*accum,len(schedule)),'nonpadding_tokens':seen_tokens,'supervised_tokens':seen_supervised,'peak_gpu_memory_bytes':torch.cuda.max_memory_allocated()}
   if (step+1)%120==0 or step+1==steps:
    v=validation();result['validation_loss']=v;cp=dest/f'checkpoint-{step+1:04d}';cp.mkdir(exist_ok=False);model.save_pretrained(cp)
    if v<best:best=v;best_path=str(cp)
    torch.save({'step':step+1,'optimizer':opt.state_dict(),'scheduler':sched.state_dict(),'python_rng':random.getstate(),'numpy_rng':np.random.get_state(),'torch_rng':torch.get_rng_state(),'cuda_rng':torch.cuda.get_rng_state_all(),'best':best,'best_path':best_path,'tokens':seen_tokens,'supervised_tokens':seen_supervised},cp/'state.pt')
    save(cp/'manifest.json',{'step':step+1,'files':{p.name:sha(p) for p in cp.iterdir() if p.is_file()}})
   logs.write(json.dumps(result)+'\n');logs.flush();log(result)
 set_peft_model_state_dict(model,load_peft_weights(best_path,device='cpu'))
 metrics=generation('selected') if args.mode=='b1' else None
 save(dest/'result.json',{'completed':True,'optimizer_steps':steps,'best_validation_loss':best,'selected_checkpoint':best_path,'validation_metrics':metrics,'elapsed_training_and_final_eval_seconds':time.monotonic()-t0,'image_exposures':len(schedule),'nonpadding_tokens':seen_tokens,'supervised_tokens':seen_supervised,'peak_gpu_memory_bytes':torch.cuda.max_memory_allocated(),'test_evaluation':False,'base_weights_modified':False})
 log('completed '+args.mode)
if __name__=='__main__':main()
