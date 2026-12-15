"""CPU-only, local tokenizer + processor reconstruction. Does not load model weights."""
import os
os.environ.update(CUDA_VISIBLE_DEVICES='',HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false')
from protocol import *
from transformers import AutoProcessor
from PIL import Image
from importlib.metadata import version
from collections import Counter
from transformers.models.qwen2_vl.image_processing_qwen2_vl import smart_resize

def main():
    pkg={k:version(k) for k in ['torch','transformers','Pillow','peft','tokenizers','numpy']}
    proc=AutoProcessor.from_pretrained(BASE,local_files_only=True,**PIXELS)
    inv=get(OLD/'history_inputs.json')
    for f,h in get(OLD/'base_hashes.json').items():
        record(ROOT/f,h)
    def read(p):
        record(p,inv[str(p.relative_to(ROOT))])
        return list(rows(p))
    val=read(A/'data/eval_validation.jsonl')
    pp={}
    for seed in SEEDS:
        name=f'goal_history_seed{seed}'
        for arm,i in [('D','I1'),('N','I1_Bm'),('I2',None)]:
            pred=read(C/'predictions'/name/i/'validation.jsonl' if i else A/'runs'/name/'predictions_validation.jsonl')
            pp[seed,arm]={x['source_id']:x for x in pred}
    def render(text):
        return proc.apply_chat_template([dict(role='system',content=T.SYSTEM),
             dict(role='user',content=[dict(type='image'),dict(type='text',text=text)])],
             tokenize=False,add_generation_prompt=True)
    tok=lambda text:proc.tokenizer.encode(render(text),add_special_tokens=False)
    widths=Counter()
    checked=0
    for j,r in enumerate(val):
        sid=r['source_id']
        with Image.open(ROOT/r['screenshot']) as im:
            assert im.size==(r['width'],r['height'])
        h,w=smart_resize(r['height'],r['width'],factor=28,**PIXELS)
        grid=[[1,h//14,w//14]]
        for arm in ('D','N','I2'):
            t=prompt(r['goal'],arm,r['history'] if arm=='I2' else None)
            n=len(tok(t))+h*w//(28*28)-1
            for seed in SEEDS:
                e=pp[seed,arm][sid]
                assert e['prompt_tokens']==n and e.get('image_grid_thw',grid)==grid,(j,seed,arm,n,e["prompt_tokens"],grid,e.get("image_grid_thw"))
                checked+=1
            if j%100==0:
                z=proc(text=[render(t)],images=[Image.open(ROOT/r['screenshot']).convert('RGB')],return_tensors='pt')
                assert int(z['input_ids'].shape[1])==n
        if r['step_id']:
            widths[len(tok(prompt(r['goal'],'R')))-len(tok(prompt(r['goal'],'U')))]+=1
    ids=get(HERE/'private/cohort.json')
    selected={i for k in ['dev','confirm'] for a in ids[k] for i in a}
    tested=0
    for r in rows(RR.parent/'v2/A/records.jsonl'):
        if r['source_id'] in selected:
            z=[tok(prompt(r['instruction'],k)) for k in ('U2','R2','S2')]
            assert len(set(map(len,z)))==1 and sum(len(set(t))>1 for t in zip(*z))==1
            tested+=1
    assert tested==len(selected)
    s=dict(packages=pkg,checked_token_counts=checked,checked_full_processor=21,
           pilot_R_minus_U_tokens=dict(widths),replication_equal_length_single_token_change=tested)
    print(s)
    save(HERE/'compatibility.json',s)
    save(HERE/'processor_inputs.json',INPUTS)
if __name__=='__main__':
    main()

