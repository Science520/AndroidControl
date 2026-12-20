from common4 import *
from bind import proc_load,torch,Image,np,ThreadPoolExecutor
def prepare(folder,xs):
    print(now(),folder,len(xs))
    d=Q/folder;d.mkdir(exist_ok=True)
    proc=proc_load(False);torch.set_num_threads(1)
    def one(ix):
        i,x=ix
        path=ROOT/x['path']
        assert digest(path)==x['sha']
        image=Image.open(path).convert('RGB')
        if 'width' in x and image.size!=(x['width'],x['height']): log('geometry mismatch',i,image.size,x['width'],x['height'])
        msgs=[dict(role='system',content=SYSTEM),dict(role='user',content=[dict(type='image'),dict(type='text',text='V4_PLACEHOLDER')])]
        form=proc.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
        assert form.count('V4_PLACEHOLDER')==form.count('<|image_pad|>')==1
        text=form.replace('V4_PLACEHOLDER',render(x,'Haab'))
        b=proc(text=[text],images=[image],return_tensors='pt')
        g=b.image_grid_thw.tolist()[0];n=int(np.prod(g))//4
        assert g[0]==1 and 64<=n<=448
        f=d/f'{i}.npy'
        pix=b.pixel_values.float().numpy()
        if f.exists():assert np.array_equal(np.load(f),pix)
        else:
            with f.open('xb') as out:np.save(out,pix)
        frame=form.replace('<|image_pad|>','<|image_pad|>'*n)
        assert proc.tokenizer.encode(frame.replace('V4_PLACEHOLDER',render(x,'Haab')),add_special_tokens=False)==b.input_ids[0].tolist()
        return dict(grid=g,frame=frame,pixels=digest(f),sha=x['sha'],source=sha(x['source_id']),size=image.size)
    with ThreadPoolExecutor(6) as pool:
        items=[]
        for a in pool.map(one,enumerate(xs)):
            items.append(a)
            if len(items)%250==0:log(folder,len(items))
    put(Q/(folder+'.index'),items,True)
    log('finished',folder,len(items))
if __name__=='__main__':
    for f in sys.argv[1:]:
        prepare(f,trainset() if f=='train' else [x for i,x in dev()] if f=='dev' else read(Q/(f+'.cases')))
