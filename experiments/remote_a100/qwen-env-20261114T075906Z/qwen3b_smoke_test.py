"""Native local Qwen adapter. No GPU execution without explicit allocation evidence."""
import argparse, hashlib, json, os, sys, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'experiments/pilot_20'))
from common import dump,sha256,verify_seal,load_jsonl,table
from runtime import PROMPT,build_prompt,load_inputs
from protocol import parse_response,invalid,evaluate
MODEL=ROOT/'experiments/remote_a100/runtime/models/qwen25_vl_3b/66285546d2b821cf421d4f5eb2576359d3770cd3'
DATA=ROOT/'experiments/remote_a100/run-20261114T045025Z-47df2e/dataset'
CONFIG={'revision':MODEL.name,'dtype':'bfloat16','attention':'sdpa','do_sample':False,'num_beams':1,'max_new_tokens':128,'min_pixels':256*28*28,'max_pixels':1280*28*28,'prompt_sha256':hashlib.sha256(PROMPT.encode()).hexdigest(),'coordinate_contract':'x_pixel=x*original_width; y_pixel=y*original_height; no clamp; half-open target boxes'}

CONFIG['runtime_sha256']=sha256(ROOT/'experiments/pilot_20/runtime.py')
CONFIG['evaluator_sha256']=sha256(ROOT/'experiments/pilot_20/protocol.py')
CONFIG['dependency_lock_sha256']=sha256(HERE/'dependency_lock.txt') if (HERE/'dependency_lock.txt').exists() else None

def parse(raw):
    # Existing parser validates duplicates, finite numeric values and unit bounds.
    # Enforce this experiment's stricter literal-JSON contract before delegation.
    try:
        obj=json.loads(raw)
        keys={'click':{'state','x','y'},'abstain':{'state','reason'}}
        if not isinstance(obj,dict) or set(obj)!=keys.get(obj.get('state'),set()): return invalid('unsupported_contract')
        if obj['state']=='abstain' and (not isinstance(obj['reason'],str) or not obj['reason'].strip()): return invalid('empty_abstention_reason')
    except (ValueError,TypeError): return invalid('malformed_json')
    return parse_response(raw,'json_unit')

def processor():
    from transformers import AutoProcessor
    return AutoProcessor.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False,min_pixels=CONFIG['min_pixels'],max_pixels=CONFIG['max_pixels'],use_fast=False)

def preprocess(proc,image_path,instruction):
    from PIL import Image
    with Image.open(image_path) as im: image=im.convert('RGB')
    messages=[{'role':'user','content':[{'type':'image'},{'type':'text','text':build_prompt(instruction)}]}]
    text=proc.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
    batch=proc(text=[text],images=[image],return_tensors='pt')
    details={'original_size':list(image.size),'image_sha256':sha256(image_path),'prompt_sha256':hashlib.sha256(build_prompt(instruction).encode()).hexdigest(),'tensor_shapes':{k:list(v.shape) for k,v in batch.items()},'tensor_dtypes':{k:str(v.dtype) for k,v in batch.items()},'image_grid_thw':batch['image_grid_thw'].tolist()}
    return batch,details

def verify_weights():
    receipt=json.loads((MODEL/'VERIFIED.json').read_text())
    reference=json.loads((ROOT/'experiments/remote_a100/run-20261114T052637Z-499086/run_status.json').read_text())
    assert sha256(MODEL/'VERIFIED.json')==reference['verification_manifest_sha256']
    assert receipt['revision']==CONFIG['revision']
    for entry in receipt['files']:
        p=MODEL/entry['path']; assert p.resolve().is_relative_to(MODEL.resolve())
        assert p.stat().st_size==entry['bytes'] and sha256(p)==entry['sha256'],entry['path']
    index=json.loads((MODEL/'model.safetensors.index.json').read_text())
    assert set(index['weight_map'].values())=={e['path'] for e in receipt['files'] if e['path'].endswith('.safetensors')}
    return receipt

def allocation(path):
    import subprocess
    a=json.loads(Path(path).read_text())
    for k in ['gpu_uuid','authorized_by','allocation_id','expires_at','exclusive']:
        if not a.get(k): raise ValueError('Allocation missing '+k)
    from datetime import datetime,timezone
    assert datetime.fromisoformat(a['expires_at'].replace('Z','+00:00'))>datetime.now(timezone.utc)
    assert a['exclusive'] is True and os.environ.get('CUDA_VISIBLE_DEVICES')==a['gpu_uuid']
    rows=subprocess.check_output(['nvidia-smi','--query-compute-apps=gpu_uuid,pid','--format=csv,noheader'],text=True)
    if any(line.split(',')[0].strip()==a['gpu_uuid'] for line in rows.splitlines()):
        raise RuntimeError('Allocated GPU still has CUDA processes; no automatic termination permitted')
    return a

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--mode',choices=['smoke','development','full'],required=True); ap.add_argument('--allocation',required=True); ap.add_argument('--out',type=Path,required=True); ap.add_argument('--smoke-receipt',type=Path); args=ap.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    assert (HERE/'cpu_validation.exit').read_text().strip()=='0', 'CPU validation/tests must pass first'
    a=allocation(args.allocation); dump(args.out/'allocation.json',a)
    if args.mode=='full':
        assert args.smoke_receipt, 'Full evaluation requires successful development smoke receipt'
        smoke=json.loads(args.smoke_receipt.read_text()); assert smoke['status']=='passed' and smoke['config']==CONFIG
        assert smoke['adapter_sha256']==sha256(__file__), 'Adapter changed since smoke'
        assert smoke['mode']=='development' and smoke['development_grounding_passed'], 'Full evaluation requires both development controls correctly grounded'
    verify_weights(); verify_seal(DATA)
    import torch
    from transformers import Qwen2_5_VLForConditionalGeneration
    assert torch.cuda.device_count()==1 and 'A100' in torch.cuda.get_device_name(0)
    torch.cuda.set_device(0); torch.cuda.reset_peak_memory_stats(); torch.manual_seed(13)
    start=time.perf_counter(); proc=processor()
    model=Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL,local_files_only=True,trust_remote_code=False,torch_dtype=torch.bfloat16,attn_implementation='sdpa',device_map={'':'cuda:0'}).eval()
    assert all(p.device.type=='cuda' for p in model.parameters())
    torch.cuda.synchronize(); load_latency=time.perf_counter()-start
    if args.mode=='full': rows=load_inputs(DATA/'model_inputs.jsonl',DATA); image_root=DATA
    else:
        rows=load_jsonl(HERE/'development/model_inputs.jsonl'); image_root=HERE/'development'
        if args.mode=='smoke': rows=rows[:1]
    predictions=[]
    with (args.out/'predictions.jsonl').open('x') as f:
        for r in rows:
            started=time.perf_counter(); batch,details=preprocess(proc,image_root/r['input']['raw_screenshot'],r['input']['current_instruction']); batch=batch.to('cuda:0')
            torch.cuda.synchronize(); gen_start=time.perf_counter()
            with torch.inference_mode(): output=model.generate(**batch,do_sample=False,num_beams=1,max_new_tokens=128)
            torch.cuda.synchronize(); gen_latency=time.perf_counter()-gen_start
            raw=proc.batch_decode(output[:,batch['input_ids'].shape[1]:],skip_special_tokens=True,clean_up_tokenization_spaces=False)[0]
            gid,slot=r['example_id'].rsplit(':',1)
            pred={'model_id':'qwen25_vl_3b','example_id':r['example_id'],'group_id':gid,'variant_id':slot,'raw_response':raw,'action':parse(raw),'preprocessing':details,'generation_seconds':gen_latency,'latency_seconds':time.perf_counter()-started}
            predictions.append(pred); f.write(json.dumps(pred)+'\n'); f.flush()
            print(json.dumps({'at':time.time(),'completed':len(predictions),'total':len(rows),'action_state':pred['action']['state']}),flush=True)
    grounding=None
    if args.mode!='full':
        from protocol import hit
        boxes=json.loads((HERE/'development/grounding.evaluator_only.json').read_text())
        grounding=all(hit(p['action'],boxes[p['example_id']],560,840) for p in predictions)
    receipt={'mode':args.mode,'development_grounding_passed':grounding,'status':'passed' if all(p['action']['state']=='click' for p in predictions) else 'output_contract_not_passed','config':CONFIG,'adapter_sha256':sha256(__file__),'model_loaded':True,'gpu':torch.cuda.get_device_name(0),'gpu_uuid':a['gpu_uuid'],'load_seconds':load_latency,'peak_allocated_bytes':torch.cuda.max_memory_allocated(),'peak_reserved_bytes':torch.cuda.max_memory_reserved(),'predictions':len(predictions)}
    dump(args.out/'execution_receipt.json',receipt)
    if args.mode=='full':
        groups=load_jsonl(DATA/'groups.evaluator_only.jsonl'); assert len(groups)==19 and len(predictions)==76
        metrics,per,errors=evaluate(groups,predictions,'episode_id',20261113,2000)
        metrics['aggregate']['abstention_rate']=sum(r['abstention_rate'] for r in per)/len(per)
        metrics['aggregate']['malformed_action_rate']=sum(p['action']['state']=='invalid' for p in predictions)/len(predictions)
        metrics['definitions']={'invalid_action_rate':'legacy non-click rate, includes abstentions','malformed_action_rate':'strict parser failures only','pair_joint_accuracy':'all four variants correct','paraphrase_consistency':'both paraphrases hit intended target, averaged over intents'}
        dump(args.out/'metrics.json',metrics); table(args.out/'per_group_results.csv',per,[]); table(args.out/'error_analysis.csv',errors,[])
    else:
        dump(args.out/'qwen3b_smoke_test.json',receipt)
        if receipt['status']!='passed' or not grounding: raise RuntimeError('Development output contract failed; preserve outputs and diagnose before full evaluation')
    from common import seal
    seal(args.out)
if __name__=='__main__': main()
