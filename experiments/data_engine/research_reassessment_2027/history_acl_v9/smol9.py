from common4 import *
sys.path.insert(0,str(W.parent/'history_acl_v8/private/ddeps'))
SM=W.parent/'history_acl_v8/private/smol'
def processor():
    from transformers import AutoProcessor
    p=AutoProcessor.from_pretrained(SM,local_files_only=True)
    p.do_image_splitting=p.image_processor.do_image_splitting=True
    p.image_size=p.image_processor.size={'longest_edge':768}
    return p
def frame(proc,txt):
    messages=[dict(role='system',content=[dict(type='text',text=SYSTEM)]),dict(role='user',content=[dict(type='image'),dict(type='text',text=txt)])]
    return proc.apply_chat_template(messages,add_generation_prompt=True,tokenize=False)
if __name__=='__main__':
    from PIL import Image
    p=processor()
    s=frame(p,'PLACE')
    inp=p(text=s,images=[Image.new('RGB',(384,768),'blue')],return_tensors='pt')
    tok=p.tokenizer
    print(type(p),tok.eos_token,tok.pad_token,tok.eos_token_id,tok.pad_token_id)
    text=tok.decode(inp.input_ids[0],clean_up_tokenization_spaces=False)
    print(text[:22],text[-50:],len(text),{k:v.shape for k,v in inp.items()})
    print(tok.encode(text,add_special_tokens=False)==inp.input_ids[0].tolist())
    from transformers import SmolVLMForConditionalGeneration as Model, AutoConfig
    import torch
    with torch.device('meta'):
        m=Model(AutoConfig.from_pretrained(SM,local_files_only=True))
    print([n for n,z in m.named_modules() if n.endswith('q_proj')][-2:])
    print(m.supports_gradient_checkpointing,m._supports_sdpa)
