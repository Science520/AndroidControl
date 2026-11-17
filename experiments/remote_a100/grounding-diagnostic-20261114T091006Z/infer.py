"""Inference reads model inputs only; scorer separately reads target annotations."""
from pathlib import Path
import json,os,sys,time,hashlib,subprocess,fcntl
from datetime import datetime,timezone
from protocols import PROMPTS,prompt,parse
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];ENV=ROOT/'experiments/remote_a100/qwen-env-20261114T075906Z'
sys.path.insert(0,str(ENV));from qwen3b_smoke_test import MODEL,processor,verify_weights
from PIL import Image

def dump(name,obj):
    with (HERE/name).open('x') as f:json.dump(obj,f,indent=2)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def pid_snapshot(pid):
    p=Path('/proc')/str(pid);s=(p/'stat').read_text();tail=s[s.rfind(')')+2:].split();return {'pid':pid,'start_ticks':tail[19],'state':tail[0]}
def main():
    gpu='GPU-85ad0f3d-6017-50ba-720c-e4016c54ae3b';assert os.environ['CUDA_VISIBLE_DEVICES']==gpu
    lock=(ROOT/'experiments/remote_a100/gpu0_androidcontrol.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    apps=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    assert not any(line.split(',')[0].strip()==gpu for line in apps.splitlines()),'GPU0 occupied'
    # Preserve exact identities of the restored genuine controller and its workers.
    previous=ROOT/'experiments/remote_a100/holder_state/pancancer-20261114T083128Z-e6d4b1'
    ids=[json.loads((previous/'restored_controller.json').read_text())['pid']]+[r['pid'] for r in json.loads((previous/'resumed_workers.json').read_text())]
    before=[pid_snapshot(p) for p in ids];dump('training_identities_before.json',before)
    dump('gpu_allocation.json',{'observed_at':datetime.now(timezone.utc).isoformat(),'gpu_uuid':gpu,'authorization':'user requested this diagnostic on available GPU0; prior exclusive research ownership authorization','compute_apps_before':apps,'holder_action':'none; original controller owns suspension','allocation_scope':'this diagnostic only'})
    verify_weights()
    rows=[json.loads(s) for s in (HERE/'preserved/development/model_inputs.jsonl').read_text().splitlines()]
    assert len(rows)==2 and len({r['input']['raw_screenshot'] for r in rows})==1
    config={'conditions':{k:{'prompt':v,'prompt_sha256':hashlib.sha256(v.encode()).hexdigest(),'coordinate_convention':'normalized [0,1], full original image width/height'} for k,v in PROMPTS.items()},'model_revision':MODEL.name,'examples_selected_before_predictions':[r['example_id'] for r in rows],'unique_screenshots':1,'selection':'all existing synthetic development instructions; no pilot groups loaded','generation':{'do_sample':False,'num_beams':1,'max_new_tokens':128,'seed':13},'condition_order':['A','B','C'],'box_diagnostic_point':'predeclared box center; report IoU separately; not an evaluation adapter'}
    dump('frozen_diagnostic_config.json',config)
    import torch
    from transformers import Qwen2_5_VLForConditionalGeneration
    assert torch.cuda.device_count()==1 and 'A100' in torch.cuda.get_device_name(0)
    torch.manual_seed(13);torch.cuda.reset_peak_memory_stats();start=time.perf_counter();proc=processor()
    model=Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'}).eval()
    torch.cuda.synchronize();load_seconds=time.perf_counter()-start
    processor_record={'image_processor':proc.image_processor.to_dict(),'processor':proc.to_dict()};dump('processor_configuration.json',processor_record)
    with (HERE/'predictions.jsonl').open('x') as f:
        for condition in config['condition_order']:
            for row in rows:
                torch.manual_seed(13)
                path=HERE/'preserved/development'/row['input']['raw_screenshot'];assert sha(path)==path.stem
                with Image.open(path) as im:image=im.convert('RGB')
                text_prompt=prompt(condition,row['input']['current_instruction'])
                messages=[{'role':'user','content':[{'type':'image'},{'type':'text','text':text_prompt}]}]
                text=proc.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
                batch=proc(text=[text],images=[image],return_tensors='pt');grid=batch['image_grid_thw'].tolist();patch=proc.image_processor.patch_size
                details={'original_wh':list(image.size),'processed_wh':[grid[0][2]*patch,grid[0][1]*patch],'image_grid_thw':grid,'patch_size':patch,'shapes':{k:list(v.shape) for k,v in batch.items()},'image_sha256':sha(path),'prompt_sha256':hashlib.sha256(text_prompt.encode()).hexdigest(),'chat_template_input_sha256':hashlib.sha256(text.encode()).hexdigest()}
                batch=batch.to('cuda:0');torch.cuda.synchronize();start=time.perf_counter()
                with torch.inference_mode():tokens=model.generate(**batch,do_sample=False,num_beams=1,max_new_tokens=128)
                torch.cuda.synchronize();elapsed=time.perf_counter()-start
                raw=proc.batch_decode(tokens[:,batch['input_ids'].shape[1]:],skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
                record={'condition':condition,'example_id':row['example_id'],'instruction':row['input']['current_instruction'],'prompt':text_prompt,'raw_response':raw,'parsed':parse(raw,condition),'preprocessing':details,'generation_seconds':elapsed}
                f.write(json.dumps(record)+'\n');f.flush();print(json.dumps({'condition':condition,'example':row['example_id'],'parsed':record['parsed'],'seconds':elapsed}),flush=True)
    after=[pid_snapshot(p) for p in ids]
    assert [(r['pid'],r['start_ticks']) for r in before]==[(r['pid'],r['start_ticks']) for r in after]
    dump('training_identities_after.json',after)
    dump('execution_receipt.json',{'status':'six_diagnostic_generations_complete','model_loaded':True,'load_seconds':load_seconds,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'genuine_jobs_identity_unchanged':True,'holder_changes':False,'full_pilot_run':False})
if __name__=='__main__':main()
