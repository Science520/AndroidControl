"""Bind one official processor per base on CPU. Only training gets targets."""
from common4 import *
import math,csv
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import torch,numpy as np
from transformers import AutoProcessor
torch.set_num_threads(1)
which=sys.argv[1]
path=base_path(which);root=data_path(which);root.mkdir(exist_ok=True)
nine=which=='q';gem=which=='g'
proc=AutoProcessor.from_pretrained(path,local_files_only=True,**(PIXELS if which in 'st' else {}))
tok=proc.tokenizer
enc=lambda s:tok.encode(s,add_special_tokens=False)
msgs=[dict(role='system',content=SYSTEM),dict(role='user',content=[dict(type='image'),dict(type='text',text='V4_PLACEHOLDER')])]
form=proc.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True,**({'enable_thinking':False} if nine else {}))
if nine:assert form.endswith('<think>\n\n</think>\n\n') or form.endswith('<|im_start|>assistant\n')
stop='<end_of_turn>' if gem else '<|im_end|>'
end=enc(stop)[0]
assert len(enc(stop))==1 and end in (1,106,151645,248046,tok.eos_token_id),end
log(which,form[-84:],end,tok.pad_token_id)
def fill(frame,text):return frame.replace('V4_PLACEHOLDER',text)
def build(folder,xs):
    d=root/folder;d.mkdir(exist_ok=True)
    check=read(B4/(folder+'.index'))
    def one(pair):
        i,x=pair;item=check[i]
        assert x['sha']==item['sha'] and sha(x['source_id'])==item['source']
        f=d/f'{i}.npy'
        p=ROOT/x['path'];assert digest(p)==x['sha']
        with Image.open(p) as image:rgb=image.convert('RGB')
        request=render(x,'Haab')
        args=dict(images=[rgb],return_tensors='pt')
        if nine:args['size']={'shortest_edge':50176,'longest_edge':351232}
        if gem:args['add_special_tokens']=False
        b=proc(text=[fill(form,request)],**args)
        ids=b.input_ids[0].tolist()
        if gem:
            grid=[1,32,32]
            frame=tok.decode(ids,skip_special_tokens=False,clean_up_tokenization_spaces=False).replace(request,'V4_PLACEHOLDER')
            assert b.token_type_ids[0].tolist()==[int(t==262144) for t in ids]
        else:
            grid=b.image_grid_thw[0].tolist();n=math.prod(grid)//4
            assert 30<=n<=460
            frame=form.replace('<|image_pad|>','<|image_pad|>'*n)
            if nine:assert b.mm_token_type_ids[0].tolist()==[int(t==tok.convert_tokens_to_ids('<|image_pad|>')) for t in ids]
        assert frame.count('V4_PLACEHOLDER')==1 and enc(fill(frame,request))==ids
        pix=b.pixel_values.float().numpy()
        if f.exists():assert np.array_equal(np.load(f),pix)
        else:
            with f.open('xb') as w:np.save(w,pix)
        return dict(frame=frame,grid=grid,pixels=digest(f),sha=x['sha'])
    if (root/(folder+'.index')).exists():return read(root/(folder+'.index'))
    with ThreadPoolExecutor(5) as pool:
        rows=[]
        for r in pool.map(one,enumerate(xs)):
            rows.append(r)
            if len(rows)%250==0:log(folder,len(rows))
    put(root/(folder+'.index'),dump(rows),True)
    return rows
def audit_words(index,xs):
    sentences=list(csv.DictReader((W/'wording.csv').open()))[:9]
    details=[]
    for z,x in zip(index,xs):
        for o in 'ak':
            for v in sentences:
                tail=v['sentence'].format(key=KEYS[o])
                text=render(x,'Ha'+o+'b').rsplit('\n',1)[0]+'\n'+tail
                a=enc(fill(z['frame'],text));k=enc(KEYS[o])
                loc=max(j for j in range(len(a)) if a[j:j+len(k)]==k)
                vid=262144 if gem else tok.convert_tokens_to_ids('<|image_pad|>')
                positions=[j for j,t in enumerate(a) if t==vid]
                details.append(dict(key=o,version=v['version'],length=len(a),distance=len(a)-loc,visual=[min(positions),max(positions)],last=a[-13:],sha=sha(dump(a)),sentence=len(enc(tail))))
    put(root/'words',dump(details),True)
    with (W/f'tokens_{which}.csv').open('w') as fp:
        w=csv.writer(fp);w.writerow('key version n tokens_min tokens_max key_to_generation_min key_to_generation_max full_min full_max vision_start_min vision_end_max suffix_variants'.split())
        for o in 'ak':
            for v in sentences:
                rs=[u for u in details if u['key']==o and u['version']==v['version']]
                w.writerow([o,v['version'],len(rs),*[fun(t[field] for t in rs) for field in ['sentence','distance','length'] for fun in (min,max)],min(u['visual'][0] for u in rs),max(u['visual'][1] for u in rs),len({tuple(t['last']) for t in rs})])
def bind():
    xs=[x for _,x in dev()]
    idx=build('dev',xs) if which!='s' else read(B4/'dev.index')
    audit_words(idx,xs)
    if which=='s':return
    train=trainset()
    for folder,x in [('dev',xs),('N',read(B4/'N.cases')),('train',train)]:
        index=build(folder,x)
        data=[]
        if folder=='train':std=read(B4/'training')
        for i,(u,m) in enumerate(zip(x,index,strict=True)):
            info=dict(grid=m['grid'],pixels=m['pixels'])
            if folder=='train':
                if std[i] is None:data.append(None);continue
                entries={}
                for h in 'ak':
                    for o in 'ak':
                        prompt=fill(m['frame'],render(u,'H'+h+o+'b'))
                        target=T.dumps(rename(u['target'],o))+stop+'\n'
                        a,b=enc(prompt),enc(target)
                        assert a+b==enc(prompt+target) and len(a+b)<2048 and b[-2]==end
                        entries[h+o]=[a,b]
                for o in 'ak':
                    a,b=entries['a'+o];c,e=entries['k'+o]
                    assert len(a)==len(c) and b==e and sum(t!=v for t,v in zip(a,c))==len(u['history'])
                data.append(dict(entries=entries,**info))
            else:
                for cell in matrix(gate=folder=='dev'):
                    text=fill(m['frame'],render(u,cell));ids=enc(text)
                    assert len(ids)+96<=2048
                    data.append(dict(folder=folder,i=i,cell=cell,donor=None,sha=u['sha'],ids=ids,text=sha(text),**info))
        if folder=='dev':put(root/'speed',dump(sorted(data,key=lambda r:-len(r['ids']))[:48]),True)
        put(root/{'dev':'gate','N':'Nb','train':'training'}[folder],dump(data),True)
        log('bound',folder,len(data))
    put(root/'bound.json',dict(eos=end,pad=tok.pad_token_id,template=sha(form),hashes={f:digest(root/f) for f in ['gate','speed','training','Nb','words']}),True)
if __name__=='__main__':bind()
