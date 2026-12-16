"""Pinned HF cache transport, checked against the independent upstream digest manifest."""
from official import *
def run():
    authorized()
    from huggingface_hub import hf_hub_download
    import hf_xet
    log('Xet available')
    data=get(J/'upstream.json')
    assert data['sha']==REV9
    def fetch(r):
        name=r['rfilename']
        p=BASE9/name
        if p.exists():
            assert digest(p)==r['lfs']['sha256']
            return
        log('Xet retrieval starts',name)
        p0=Path(hf_hub_download(repo_id=repo,revision=REV9,filename=name,local_dir=J/'exact-cache',token=False,endpoint='https://huggingface.co'))
        assert p0.stat().st_size==r['size'] and digest(p0)==r['lfs']['sha256']
        if not p.exists():os.link(p0,p)
        log('Xet verified',name)
    selection=sorted([r for r in data['siblings'] if r['rfilename'].endswith('.safetensors')],key=lambda r:r['size'])
    assert len(selection)==4
    fetch(selection[0])
    with ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(fetch,selection[1:]))
if __name__=='__main__':run()
