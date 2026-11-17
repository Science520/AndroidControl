"""Frozen native Qwen feature pilot. Source actions never enter the encoder inputs."""
import argparse,json,os,time,collections
from pathlib import Path
import numpy as np
from PIL import Image
import torch
from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration
from common import *
ap=argparse.ArgumentParser();ap.add_argument('--data',default='datasets/unified_v2/pilot.jsonl');ap.add_argument('--run',default='runs/representations_v1');a=ap.parse_args();O=BASE/a.run;O.mkdir(parents=True,exist_ok=True);data=BASE/a.data;rows=list(readl(data));assert rows and all(r['split'] in ['train','unassigned'] for r in rows)
registry=json.loads((BASE/'registry/encoders.json').read_text())['encoders'][0];model_path=Path(registry['path']);torch.set_num_threads(4);torch.manual_seed(2027)
config={'input_sha256':sha(data),'revision':registry['revision'],'registry_sha256':sha(BASE/'registry/encoders.json'),'code_sha256':sha(Path(__file__)),'batch_size':4,'dtype':'bfloat16','attention':'sdpa','global_pixels':[64*28*28,256*28*28],'region_pixels':[64*28*28,128*28*28],'text_max_tokens':256,'vision_pool':'mean native visual merger tokens, L2 normalized','text_pool':'masked mean last text decoder states, L2 normalized; uncalibrated semantic similarity','source_label_input':False}
if (O/'config.json').exists():assert json.loads((O/'config.json').read_text())==config,'new run required for changed config'
else:save(O/'config.json',config)
if (O/'manifest.json').exists():
 for f in json.loads((O/'manifest.json').read_text())['files']:assert sha(O/f['path'])==f['sha256']
 log('Already complete, verified manifest');raise SystemExit(0)
for f in registry['files']:assert sha(model_path/f['path'])==f['sha256']
log('1/5 load verified frozen Qwen3B on allocated idle device; budget<=16GiB estimated, <=30min')
assert torch.cuda.is_available();start=time.monotonic();model=Qwen2_5_VLForConditionalGeneration.from_pretrained(model_path,torch_dtype=torch.bfloat16,device_map={'':'cuda:0'},attn_implementation='sdpa',local_files_only=True).eval();model.requires_grad_(False);proc=AutoProcessor.from_pretrained(model_path,local_files_only=True,min_pixels=64*28*28,max_pixels=256*28*28);torch.cuda.reset_peak_memory_stats()
def norm(x):return torch.nn.functional.normalize(x.float(),dim=-1)
def vision(images,max_pixels=256*28*28):
 inp=proc.image_processor(images=images,return_tensors='pt',min_pixels=64*28*28,max_pixels=max_pixels);grid=inp['image_grid_thw'];sizes=(grid.prod(-1)//4).tolist()
 with torch.inference_mode():out=model.visual(inp['pixel_values'].to('cuda',torch.bfloat16),grid_thw=grid.to('cuda'))
 vec=torch.stack([norm(chunk.mean(0)) for chunk in out.split(sizes)])
 return vec.cpu().numpy(),grid.tolist()
images={}
for r in rows:
 for s in [r['screenshot'],r['next_screenshot']]:
  if s:images[s['sha256']]=s
ordered=sorted(images);(O/'shards').mkdir(exist_ok=True);matrix=[];image_meta=[]
log(f'2/5 encode {len(ordered)} unique current/next images in batches of4')
for bi in range(0,len(ordered),4):
 keys=ordered[bi:bi+4];path=O/'shards'/f'images-{bi:05}.npz';meta=path.with_suffix('.json')
 if path.exists() and meta.exists():
  m=json.loads(meta.read_text());assert m['sha256']==sha(path) and m['keys']==keys;vec=np.load(path)['vectors'];grids=m['grids']
 else:
  ims=[Image.open(ROOT/images[k]['path']).convert('RGB') for k in keys];vec,grids=vision(ims);tmp=path.with_suffix('.tmp.npz');np.savez(tmp,vectors=vec);tmp.rename(path);save(meta,{'keys':keys,'grids':grids,'sha256':sha(path)})
 matrix.extend(vec);image_meta.extend([{'sha256':k,'original':images[k],'grid_thw':g,'processed_size':[g[2]*14,g[1]*14]} for k,g in zip(keys,grids)]);log(f'Image batch {bi//4+1}, {min(bi+4,len(ordered))}/{len(ordered)}')
np.save(O/'screenshot_embeddings.npy',np.asarray(matrix,dtype=np.float32));save(O/'screenshot_index.json',image_meta);lookup={k:v for k,v in zip(ordered,matrix)}
log('3/5 instruction hidden states; no action, tree, labels or other instructions in each input')
textvec=[];textmeta=[]
for bi in range(0,len(rows),4):
 rr=rows[bi:bi+4];texts=[r['instruction'] for r in rr];tokens=proc.tokenizer(texts,padding=True,truncation=True,max_length=256,return_tensors='pt').to('cuda');mask=tokens['attention_mask']
 with torch.inference_mode():hidden=model.model(input_ids=tokens['input_ids'],attention_mask=mask,use_cache=False,return_dict=True).last_hidden_state;vec=norm((hidden.float()*mask[:,:,None]).sum(1)/mask.sum(1)[:,None])
 textvec.extend(vec.cpu().numpy());textmeta.extend([{'source_id':r['source_id'],'instruction_sha256':digest(r['instruction']),'token_count':len(proc.tokenizer(r['instruction'])['input_ids']),'truncated':len(proc.tokenizer(r['instruction'])['input_ids'])>256} for r in rr])
np.save(O/'instruction_embeddings.npy',np.asarray(textvec,dtype=np.float32));save(O/'instruction_index.json',textmeta)
log('4/5 fixed visual regions and source UI-element crops; source bounds are not functional proofs')
regions=[];regionvec=[];layouts=[]
for ri,r in enumerate(rows):
 s=r['screenshot'];w,h=s['width'],s['height'];bounds=[{'box':[0,0,w,h//2],'kind':'fixed_top_half','source_channel':'geometric_partition'},{'box':[0,h//2,w,h],'kind':'fixed_bottom_half','source_channel':'geometric_partition'}];elements=[]
 if r.get('elements'):
  elements=[{'box':e['bbox'],'kind':e.get('type','unknown'),'source_channel':'publisher_element_annotation','source_element_id':e.get('idx')} for e in r['elements']]
 elif r.get('accessibility_tree'):
  tree=json.loads((ROOT/r['accessibility_tree']['path']).read_text())
  for e in tree.get('nodes',[]):
   b=e.get('bounds_in_screen',{})
   if e.get('is_visible_to_user') and (e.get('text') or e.get('content_description')) and all(k in b for k in ['left','top','right','bottom']):elements.append({'box':[b['left'],b['top'],b['right'],b['bottom']],'kind':e.get('class_name'),'source_channel':'accessibility_geometry_only','source_element_id':e.get('unique_id')})
 valid=[e for e in elements if len(e['box'])==4 and all(type(v) in [int,float] and np.isfinite(v) for v in e['box']) and 0<=e['box'][0]<e['box'][2]<=w and 0<=e['box'][1]<e['box'][3]<=h];bounds+=valid[:2]
 layouts.append({'source_id':r['source_id'],'valid_source_elements':len(valid),'invalid_source_elements':len(elements)-len(valid),'normalized_bounds':[[b/w if i%2==0 else b/h for i,b in enumerate(e['box'])] for e in valid],'source_geometry_does_not_verify_clickability':True})
 im=Image.open(ROOT/s['path']).convert('RGB');vec,grid=vision([im.crop(b['box']) for b in bounds],128*28*28);regionvec.extend(vec);regions.extend([{'source_id':r['source_id'],**b,'grid_thw':g,'source_image_sha256':s['sha256']} for b,g in zip(bounds,grid)])
 if (ri+1)%8==0:log(f'Region examples {ri+1}/{len(rows)}')
np.save(O/'region_embeddings.npy',np.asarray(regionvec,dtype=np.float32));save(O/'region_index.json',regions);save(O/'layout_representations.json',layouts)
log('5/5 temporal deltas and episode means; preserve raw action association')
temporal=[];tmeta=[];eps=collections.defaultdict(list)
for r in rows:
 v=lookup[r['screenshot']['sha256']];eps[r['dataset_id']+':'+r['episode_id']].append(v)
 if r['next_screenshot']:
  nxt=lookup[r['next_screenshot']['sha256']];temporal.append(nxt-v);tmeta.append({'source_id':r['source_id'],'next_sha256':r['next_screenshot']['sha256'],'source_action':r['action'],'action_embedding':'not_learned; raw action conditioning metadata only','basis':r['provenance']['next_state_basis'],'visual_cosine_change':float(1-np.dot(v,nxt))})
np.save(O/'temporal_embeddings.npy',np.asarray(temporal,dtype=np.float32).reshape(-1,2048));save(O/'temporal_index.json',tmeta);np.save(O/'episode_embeddings.npy',np.stack([np.mean(v,axis=0) for v in eps.values()]));save(O/'episode_index.json',list(eps))
metrics={'seconds':time.monotonic()-start,'unique_images':len(ordered),'instructions':len(rows),'regions':len(regions),'temporal_pairs':len(temporal),'peak_gpu_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_gpu_reserved_bytes':torch.cuda.max_memory_reserved(),'invalid_outputs':0,'feature_failures':0,'encoder':'frozen Qwen native features; no learned semantic calibration','entities_and_attributes':'not extracted; no unsupported entity labels synthesized','gpu_name':torch.cuda.get_device_name(0)};metrics['images_per_second_end_to_end']=len(ordered)/metrics['seconds'];save(O/'metrics.json',metrics);seal(O,{'kind':'representation-pilot-v1','config':config,'metrics':metrics});log('Completed '+str(metrics))
