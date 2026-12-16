"""Seal the new runtime, chat inputs and modality assignment separately for each stage."""
from design9 import *
def runtime():
    import importlib.metadata as md
    import torch,transformers,accelerate,numpy
    import tokenizers,torchvision
    assert os.getenv('CUDA_VISIBLE_DEVICES')==''
    assert sys.prefix==str(J/'env')
    versions={k:md.version(k) for k in ['torch','transformers','accelerate','numpy','huggingface-hub','regex','Pillow','safetensors','torchvision','tokenizers','triton','nvidia-cuda-runtime-cu12']}
    assert versions['transformers']=='5.4.0'
    paths={}
    for name in ('torch','transformers','accelerate','tokenizers','torchvision','regex','huggingface-hub'):
        dist=md.distribution(name)
        for f in dist.files:
            if str(f).endswith('.dist-info/RECORD'):paths[name]=digest(Path(dist.locate_file(f)))
    save(N/'runtime.json',dict(python=sys.version,versions=versions,records=paths))
    for f in ('models/qwen3_5/modeling_qwen3_5.py','models/qwen3_vl/processing_qwen3_vl.py','processing_utils.py','generation/utils.py'):
        record(Path(transformers.__file__).parent/f)
    save(J/'runtime_files',dict(INPUTS))
def verify_input(ph):
    import torch,numpy as np
    from PIL import Image
    from bind import proc_load,render
    assert ph in ('dev','B9')
    if ph=='B9':assert get(N/'gate_dev.json')['pass']
    assert os.getenv('CUDA_VISIBLE_DEVICES')==''
    proc=proc_load(True)
    c='dev' if ph=='dev' else 'B';k=4 if c=='dev' else 7
    bound=get(J/f'{ph}.bound')
    assert digest(J/f'{ph}.bound')==get(N/f'{ph}_tokens.json')['binding']
    req=get(J/f'{c}.req')
    assert req==requests(c)
    lookup={x['id']:x for x in req}
    assert len(bound)==k*(120 if ph=='dev' else 1000)
    masks=[]
    for i in range(0,len(bound),k):
        if i%(100*k)==0:log(ph,i,'rendered requests verified')
        z=bound[i:i+k]
        img=ROOT/lookup[z[0]['id']]['path']
        assert digest(img)==z[0]['sha']
        with Image.open(img) as orig:rgb=orig.convert('RGB')
        for b in z:
            r=lookup[b['id']]
            assert r['sha']==b['sha']==z[0]['sha']
            text=render(proc,r['text'],True,b['native'])
            assert sha(text)==b['prefix'] and text.endswith('<think>\n\n</think>\n\n')
            mm=proc.create_mm_token_type_ids([b['ids']])[0]
            assert all(t==int(tok==248056) for t,tok in zip(mm,b['ids'],strict=True))
            assert sum(mm)==int(np.prod(b['grid']))//4 and b['tokens']==len(b['ids'])
            masks.append(sha(dump(mm)))
            if ph=='dev' or i%(50*k)==0:
                v=proc(text=[text],images=[rgb],return_tensors='pt',size={'shortest_edge':50176,'longest_edge':351232})
                assert v['input_ids'][0].tolist()==b['ids'] and v['mm_token_type_ids'][0].tolist()==mm
                assert v['image_grid_thw'][0].tolist()==b['grid']
                cache=J/f'cache_{ph}'/f"{b['index']}.npy"
                assert digest(cache)==b['visual'] and np.array_equal(v['pixel_values'].float().numpy(),np.load(cache,allow_pickle=False))
        for a,d in ([(0,1),(2,3)] if ph=='dev' else [(1,2)]):
            assert sum(x!=y for x,y in zip(z[a]['ids'],z[d]['ids'],strict=True))==1
    save(J/f'{ph}.modality',masks)
    log('PASS token and image modalities',len(masks))
def freeze(ph):
    assert ph in ('dev','B3','B9')
    assert get(N/'gate_A.json')['pass']
    files=[N/'gate_A.json',N/'gate_A_digest.json',N/'A_scores.json',N/'model.json',N/'runtime.json',N/'ready.py',J/'upstream.json']
    model=get(N/'model.json')
    assert model['rev']==REV9 and model['model']=='Qwen/Qwen3.5-9B' and digest(J/'upstream.json')==model['metadata']
    pinned={}
    for name,v in model['files'].items():
        if name.endswith('.safetensors'):assert v['sha256']==v['upstream']
        pinned[BASE9/name]=v['sha256']
    assert sum(p.suffix=='.safetensors' for p in pinned)==4
    if ph!='dev':
        assert get(N/'gate_dev.json')['pass']
        files.extend([N/'gate_dev.json',N/'gate_dev_digest.json',N/'dev_gpu.json'])
    if ph!='B3':
        files.extend([N/x for x in ('inspect9.py','specialize.py','modality.diff','stats9.py','development9.py','worker9.py','launch9.sh','design9.py','audit_gpu9.py','recheck9.py')])
        files.extend([J/'runtime_files',jobfile(ph),J/f'{ph}.bound',J/f'{ph}.modality',N/f'{ph}_tokens.json'])
        for f,d in get(J/'runtime_files').items():pinned[ROOT/f]=d
    assert get(jobfile(ph))==spec(ph)
    for f in files:pinned[f]=digest(f)
    target=N/f'{ph}.sha256'
    data=''.join(f'{d}  {f.relative_to(ROOT)}\n' for f,d in sorted(pinned.items()))
    if target.is_file():assert target.read_text()==data
    else:
        with target.open('x') as f:f.write(data)
        target.chmod(0o400)
    log('sealed',ph,len(pinned),digest(target))
if __name__=='__main__':
    if sys.argv[1]=='runtime':runtime()
    elif sys.argv[1]=='verify':verify_input(sys.argv[2])
    elif sys.argv[1]=='freeze':freeze(sys.argv[2])
