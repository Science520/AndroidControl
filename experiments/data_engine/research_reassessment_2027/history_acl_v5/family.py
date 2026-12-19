from common4 import *
def stops(which,tok):
    if which=='q':return [248044,248046]
    if which=='t':return [tok.eos_token_id]
    from transformers import GenerationConfig
    e=GenerationConfig.from_pretrained(base_path(which),local_files_only=True).eos_token_id
    return list(e) if type(e)==list else [e]
def proof(which):
    path=base_path(which)
    if which=='q':
        ref=read(J/'upstream.json')
        assert ref['sha']==REV9
        assets=[(path/v['rfilename'],v['size'],v.get('lfs',{}).get('sha256',v['blobId'])) for v in ref['siblings'] if (path/v['rfilename']).exists()]
        assert len([t for t in assets if t[0].suffix=='.safetensors'])==4
    else:
        from acquire import jobs
        assets=[(p,n,h) for p,_,n,h in jobs('gemma' if which=='g' else 'tars')]
    bound=read(data_path(which)/'bound.json')
    for f,h in bound['hashes'].items():assert digest(data_path(which)/f)==h
    m={}
    for f,n,tag in assets:
        assert f.stat().st_size==n
        if len(tag)==40:
            assert hashlib.sha1(f'blob {n}\0'.encode()+f.read_bytes()).hexdigest()==tag
        else:assert digest(f)==tag,f.name
        m[f.name]=tag
    idx,=path.glob('*.index.json')
    assert set(read(idx)['weight_map'].values())=={k for k in m if k.endswith('.safetensors')}
    put(W/f'base_{which}.json',dict(files=m,binding=bound),True)
    log('base and renderer verified',which,len(m))
if __name__=='__main__':proof(sys.argv[1])
