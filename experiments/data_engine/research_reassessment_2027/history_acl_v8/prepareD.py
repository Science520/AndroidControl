from smol8 import *
from render8 import *
from PIL import Image
import numpy as np
from concurrent.futures import ThreadPoolExecutor
J=W.parent/'history_acl_v7/private'
GATES={k[:3]:k[:3] for k in matrix(gate=True)}
def prepare():
    p=processor();tok=p.tokenizer
    def enc(s):return tok.encode(s,add_special_tokens=False)
    mark='V8_PLACEHOLDER'
    example=Image.new('RGB',(384,768),'blue')
    def encode_image(im):
        pic=p.image_processor(images=[[im]],return_tensors='np',size=p.image_size,do_image_splitting=True)
        assert pic.pixel_attention_mask.all() and pic.pixel_values.shape==(1,3,3,384,384)
        return pic.pixel_values[0].astype(np.float32)
    def form(s):return p(text=frame(p,s),images=[example],return_tensors='np')
    model=form(mark)
    assert np.array_equal(encode_image(example),model.pixel_values[0])
    template=tok.decode(model.input_ids[0],clean_up_tokenization_spaces=False)
    assert template.count(mark)==1 and template.count('<image>')==243
    assert tok.eos_token_id==49279 and tok.pad_token_id==2
    def tokens(s):
        t=template.replace(mark,s);ids=enc(t)
        assert len(ids)+96<=2048 and ids.count(49190)==243 and tok.decode(ids,clean_up_tokenization_spaces=False)==t
        return ids
    assert tokens('test')==form('test').input_ids[0].tolist()
    tr=trainset()
    cases={'train':tr,'dev':[x for _,x in dev()],'R':read(Q/'R.cases')}
    meta={}
    home=Q/'smol_cache';home.mkdir(exist_ok=True)
    valid=read(J/'training')
    for folder,xs in cases.items():
        path=home/folder;path.mkdir(exist_ok=True)
        def convert(k):
            if folder=='train' and not valid[k]:return None
            x=xs[k];fp=ROOT/x['path']
            assert x['sha']==digest(fp)
            f=path/(str(k)+'.npy')
            if not f.exists():
                with Image.open(fp) as im:
                    im=im.convert('RGB').resize((384,768),Image.Resampling.LANCZOS)
                a=encode_image(im)
                assert np.isfinite(a).all() and np.all(np.any(a!=0,axis=(1,2,3)))
                temp=f.with_suffix('.tmp')
                with temp.open('wb')as out:np.save(out,a,allow_pickle=False)
                temp.replace(f)
            return dict(pixels=digest(f),grid=[3,384,384],sha=x['sha'])
        with ThreadPoolExecutor(4) as pool:
            meta[folder]=list(pool.map(convert,range(len(xs))))
        log('pixels',folder,len(xs))
    for name,rows0 in [('gate',[(i,'dev',k,s)for i in range(200)for k,s in GATES.items()]),('rep',[(v['i'],v['folder'],v['cell'],None)for v in read(Q/'C')])]:
        items=[]
        for i,f,c,spec in rows0:
            x=cases[f][i]
            txt=make(x,spec,0) if spec else present(x,c)
            items.append(dict(i=i,folder=f,cell=c,ids=tokens(txt),**meta[f][i]))
        assert len(items)==(1200 if name=='gate' else 3351)
        put(home/name,dump(items),True)
        log('evaluation',name,len(items))
    for seed in [413,414,*range(5106,5111)]:
        if seed<500:
            n=3200 if seed==413 else 3400
            plan=read(B4/f'{seed}.plans')['50'][:n]
            assert len(plan)==n
            schedules=dict(full=plan,pilot=plan)
        else:
            orig=read(J/f'{seed}.plans')
            schedules=dict(parent=orig['parent'],full=orig['full'],complete=orig['complete'],deletion=orig['mixed'],both=read(Q/f'{seed}.plans')['both'])
        table=[dict(**z,entries={}) if z else None for z in meta['train']]
        for arm,schedule in schedules.items():
            if arm=='full':continue
            for j,(i,key) in enumerate(schedule):
                x=tr[i]
                if key in table[i]['entries']:continue
                if key.startswith('Z'):
                    z,k=schedules['complete'][j]
                    assert z==i and key=='Z'+str(j)
                    prompt=make(x,'Z'+k,sha(f'v8train|{seed}|{j}'))
                else:
                    k=key[-2:]
                    prompt=make(x,('T' if key.startswith('T') else 'H')+k,0)
                a=tokens(prompt)
                reply=' '+T.dumps(rename(x['target'],k[1]))+tok.eos_token
                b=enc(reply)
                assert a+b==enc(template.replace(mark,prompt)+reply) and b[-1]==49279 and len(a+b)<2048
                table[i]['entries'][key]=[a,b]
        put(home/f'{seed}.plans',dump(schedules),True)
        put(home/f'{seed}.train',dump(table),True)
        log('built',seed)
if __name__=='__main__':prepare()
