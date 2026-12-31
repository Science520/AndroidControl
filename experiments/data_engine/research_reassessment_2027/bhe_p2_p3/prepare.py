"""Native paired tensors on CPU. Private input signatures exclude labels."""
from study import *
from formats import *
from PIL import Image
import numpy as np
def main(m,old):
    setup(m)
    import torch,transformers as hf,peft
    from render9 import SYSTEM
    from common4 import PIXELS
    torch.set_num_threads(2)
    p=hf.AutoProcessor.from_pretrained(MODELS[m],local_files_only=True,trust_remote_code=False,**(PIXELS if m in 'qt' else {}))
    p.tokenizer.padding_side='left'
    def msg(sys,text):
        system=sys if m!='e' else [dict(type='text',text=sys)]
        conv=[dict(role='system',content=system),dict(role='user',content=[dict(type='image'),dict(type='text',text=text)])]
        return p.apply_chat_template(conv,tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if m=='e' else {}))
    versions=dict(torch=torch.__version__,transformers=hf.__version__,peft=peft.__version__,pad=p.tokenizer.pad_token_id)
    log(m,versions)
    folder=D/m;folder.mkdir(exist_ok=True)
    cases=read(D/'cases');ix=read(Q/'Q2.index')
    olddata=read(old/'inputs.json') if m=='q' else {}
    dv=[x for x in read(Q/'family/dev') if tap(x)][:7]
    fake=dict(history=[dict(action='click',x=.25,y=.5),dict(action='type',text='a "px" x \\ direction')],source_id='fixture',goal='Example x px')
    cases={'smoke':[fake]+dv,**cases}
    output={}
    for panel,items in cases.items():
        out=[]
        for i,x in enumerate(items):
            dest=folder/(panel+str(i)+'.npz')
            meta=dest.with_suffix('.json')
            if meta.exists():
                row=read(meta);assert digest(dest)==row['file'] and row['case']==sha(dump(x))
                out.append(row);continue
            if x==fake:im=Image.new('RGB',(360,720),'white')
            else:
                assert digest(A/x['path'])==x['sha']
                with Image.open(A/x['path']) as pic:im=pic.convert('RGB')
            if m=='g':im.thumbnail((444,784) if im.height>=im.width else (784,444),Image.Resampling.LANCZOS)
            variants=prompts(x);texts=[msg(*z) for z in variants.values()]
            inputs={};arrays={}
            # One full native processor pass per variant. All visual tensors must agree.
            for h,txt in zip(variants,texts):
                b=dict(p(images=[[im]] if m=='e' else [im],text=[txt],padding=True,return_tensors='pt',**({'add_special_tokens':False} if m in 'ge' else {})))
                ids=b.pop('input_ids')[0].tolist()
                assert len(ids)+96<=2048 and b.pop('attention_mask').all()
                extras={k:b.pop(k)[0].tolist() for k in ('token_type_ids','mm_token_type_ids') if k in b}
                for k,v in b.items():
                    w=v.numpy()
                    if k in arrays:assert np.array_equal(arrays[k],w)
                    else:arrays[k]=w
                inputs[h]=dict(ids=ids,extras=extras,text=sha(txt))
                if m=='q' and panel=='A':
                    assert np.array_equal(np.load(Q/'Q2'/f'{i}.npy'),arrays['pixel_values'])
                    if h in P2:
                        oldx=olddata[str(i)][h]
                        assert oldx['ids']==ids and oldx['grid']==arrays['image_grid_thw'][0].tolist()
                        assert sha(ix[i]['frame'].replace('V4_PLACEHOLDER',variants[h][1]))==oldx['text']
            if i==0:log(panel,{k:v.shape for k,v in arrays.items()},len(ids),extras.keys())
            if dest.exists():
                with np.load(dest) as v:assert all(np.array_equal(v[k],a) for k,a in arrays.items())
            else:
                tmp=dest.with_suffix('.part')
                with open(tmp,'wb') as w:np.savez(w,**arrays)
                tmp.chmod(0o400);os.replace(tmp,dest)
            row=dict(file=digest(dest),case=sha(dump(x)),tap=tap(x),inputs=inputs)
            put(meta,row);out.append(row)
            if (i+1)%50==0:log(m,panel,i+1)
        output[panel]=out
    put(D/(m+'.inputs'),dump(dict(versions=versions,panels=output)))
    log(m,'prepared')
if __name__=='__main__':main(sys.argv[1],Path(sys.argv[2]))
