"""CPU readiness check, single-image rendering and grid audit without labels or inference."""
from design import *
from importlib.metadata import version
from PIL import Image
def check():
    assert os.getenv('CUDA_VISIBLE_DEVICES')=='' and get(N/'gate_A.json')['pass']
    for k in ('torch','transformers','accelerate','Pillow','tokenizers','torchvision','numpy','safetensors','huggingface-hub'):
        log(k,version(k))
    from bind import proc_load,render
    import torch,inspect
    import transformers
    from transformers import Qwen3_5ForConditionalGeneration,AutoConfig
    log('model signature',inspect.signature(Qwen3_5ForConditionalGeneration.forward))
    config=AutoConfig.from_pretrained(BASE9,local_files_only=True)
    assert config.architectures==['Qwen3_5ForConditionalGeneration']
    proc=proc_load(True)
    log('processor loaded',type(proc).__name__,proc.image_processor.patch_size,proc.image_processor.merge_size)
    size={'shortest_edge':50176,'longest_edge':351232}
    dev=get(J/'dev.req')[0]
    with Image.open(ROOT/dev['path']) as image:
        rgb=image.convert('RGB')
    for native in (False,True):
        prefix=render(proc,dev['text'],True,native)
        suffix=prefix.split('<|im_start|>assistant')[-1]
        log('generation boundary',repr(suffix))
        test=proc(text=[prefix],images=[rgb],return_tensors='pt',size=size)
        log('keys',list(test.keys()),'grid',test['image_grid_thw'].tolist(),'tokens',test['input_ids'].shape[1])
        assert torch.sum(test['input_ids']==config.image_token_id)==int(test['image_grid_thw'].prod())//4
    # Geometry fixtures in both orientations, no model calls. Check displayed corners and center.
    for wh in ((1080,2400),(2400,1080)):
        rgb=Image.new('RGB',wh,(40,40,40))
        from PIL import ImageDraw
        draw=ImageDraw.Draw(rgb)
        for x,y,color in [(0,0,'red'),(.5,.5,'green'),(1,1,'blue')]:
            u=(wh[0]-1)*x;v=(wh[1]-1)*y
            draw.rectangle((u-50,v-50,u+50,v+50),fill=color)
        t=proc(text=[prefix],images=[rgb],return_tensors='pt',size=size)
        one,gh,gw=t['image_grid_thw'][0].tolist()
        assert one==1
        w,h=gw*16,gh*16
        assert abs(w/h-wh[0]/wh[1])<0.1
        # Reverse temporal duplication, grid merge and patch packing.
        p=t['pixel_values'].view(gh//2,gw//2,2,2,3,2,16,16).permute(4,5,0,2,6,1,3,7).contiguous().view(3,2,h,w)[:,0]
        assert [int(p[:,i,j].argmax()) for i,j in [(0,0),(h//2,w//2),(h-1,w-1)]]==[0,1,2]
        for i in (0,500,1000):
            assert to_unit(dump({'action':'click','x':i,'y':i}))==dict(action='click',x=i/1000,y=i/1000)
        assert not to_unit(dump(dict(action='click',x=1001,y=-1)))
        log('PASS markers and coordinate conversion',wh,'resized',w,h)
    log('PASS CPU interface check')
if __name__=='__main__':check()
