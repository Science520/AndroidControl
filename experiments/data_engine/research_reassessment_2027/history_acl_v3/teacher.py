"""Both canonical paths share a prefix. The tokenizer check proves one divergent token each."""
from protocol3 import *
from collections import Counter
def forward(base,proc,b,ph,s,d):
    import torch,numpy as np
    tok=proc.tokenizer;pad=tok.pad_token_id
    head=base.lm_head.forward
    base.lm_head.forward=lambda h:head(h[:,-1:,:])
    image_forward=base.visual.forward
    def images(pixels,grid_thw):
        shape=grid_thw[:1];n=len(grid_thw);block=pixels.view(n,int(shape.prod()),-1)
        assert torch.equal(shape.expand_as(grid_thw),grid_thw) and torch.equal(block[:1].expand_as(block),block)
        return image_forward(block[0],grid_thw=shape).repeat(n,1)
    base.visual.forward=images
    def logits(ds,px):
        seq=[v[0]['ids']+v[2]['common'] for v in ds]
        w=max(map(len,seq));n=len(seq)
        ids=torch.tensor([[pad]*(w-len(t))+t for t in seq],device='cuda')
        mask=torch.tensor([[0]*(w-len(t))+[1]*len(t) for t in seq],device='cuda')
        grid=torch.tensor([v[0]['grid'] for v in ds],device='cuda')
        pos,_=base.get_rope_index(input_ids=ids,image_grid_thw=grid,attention_mask=mask)
        assert tuple(pos.shape)==(3,n,w) and mask[:,-1].all()
        out=base(input_ids=ids,attention_mask=mask,image_grid_thw=grid,pixel_values=px.repeat(n,1),position_ids=pos,use_cache=False,return_dict=True)
        assert out.logits.shape[:2]==(n,1)
        return out.logits[:,0].float(),pos,mask
    total=0
    with torch.inference_mode(), (d/f'{s}.jsonl').open('x') as fout:
        for i in range(0,len(b),4):
            block=b[i:i+4];z=block[0]; file=ROOT/z['cache']
            assert digest(file)==z['visual'] and all(u['visual']==z['visual'] and u['index']==i//4 for u in block)
            px=torch.from_numpy(np.load(file,allow_pickle=False)).to('cuda')
            ds=[(u,r,u['query'][r]) for u in block for r in 'pqr']
            assert len(ds)==12
            raw,pos,mask=logits(ds,px)
            assert torch.isfinite(raw).all()
            lp=raw.log_softmax(-1)
            if i==0:
                fixture=[]
                for j in [0,4,11]:
                    one,p0,m0=logits([ds[j]],px)
                    assert torch.equal(p0[:,0],pos[:,j,mask[j].bool()])
                    idx=[p[0] for p in ds[j][2]['tails']]
                    gap=float((one[0,idx]-raw[j,idx]).abs().max())
                    dif=float((one[0].log_softmax(-1)[idx]-lp[j,idx]).abs().max())
                    fixture.append(dict(j=j,pad=int((mask[j]==0).sum()),gap=gap,lp_error=dif,positions_equal=True,logits=one[0,idx].tolist(),batched=raw[j,idx].tolist()))
                put(d/f'{s}.fixture',fixture,True)
                assert max(x['lp_error'] for x in fixture)<1.25 and max(x['gap'] for x in fixture)<1.25
            for j,(u,r,info) in enumerate(ds):
                a,g=info['tails'];assert len(a)==len(g)==1 and a!=g
                idx=[a[0],g[0]]
                kept=lp[j,idx].tolist();pair=raw[j,idx].tolist();den=float(torch.logsumexp(raw[j],dim=0))
                assert abs(pair[0]-pair[1]-kept[0]+kept[1])<1e-4
                alt=1-sum(math.exp(m) for m in kept)
                assert -1e-6<alt<=1
                for t in range(2):
                    print(dump(dict(i=i//4,s=s,id=u['id'],binding=sha(dump(u)),a=u['arm'],r=r,t=t,tail=idx[t],logp=kept[t],logit=pair[t],den=den,other=max(0.,alt),reserved=torch.cuda.max_memory_reserved())),file=fout)
                    total+=1
            fout.flush()
            if i%40==0 or i+4==len(b):log('rows',total,'of',len(b)*6,'peak_MiB',torch.cuda.max_memory_allocated()//1048576)
    log('complete',total,'plus six fixture paths')
