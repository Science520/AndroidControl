"""Pinned official snapshot. All network operations require the signed-off A record."""
from design import *
import shutil,tempfile,resource,hashlib
from concurrent.futures import ThreadPoolExecutor
import requests
repo='Qwen/Qwen3.5-9B'
def authorized():
    a=get(N/'gate_A.json')
    assert a['pass'] and all(a['checks'].values()) and digest(N/'gate_A.json')==get(N/'gate_A_digest.json')['sha256']
    assert a['freeze']==digest(N/'FREEZE.sha256') and a['proof']['rows']==21000
    assert a['proof']['gpu']==digest(N/'A_gpu.json') and a['score_sha']==digest(N/'A_scores.json')
    assert get(N/'A_gpu.json')['verified']
    assert not get(D0/'private/site/experiments/gui_factory/resource_manager/v5_selective/private/allocations.json')
    subprocess.run(['sha256sum','--quiet','-c',str(N/'FREEZE.sha256')],check=True)
def quota():
    free=shutil.disk_usage(J).free
    limit=resource.getrlimit(resource.RLIMIT_FSIZE)[0]
    need=25*2**30
    assert free>need and (limit==-1 or limit>need)
    log('filesystem available',free,'file limit',limit)
    # Verify allocatable capacity for this account on this exact filesystem.
    with tempfile.TemporaryFile(dir=J) as f:
        try:
            os.posix_fallocate(f.fileno(),0,need)
            assert os.fstat(f.fileno()).st_size==need
            check='posix_fallocate'
        except OSError as exc:
            if exc.errno not in (38,95):raise
            chunk=b'\0'*(16*2**20)
            for i in range(need//len(chunk)):
                f.write(chunk)
                if i%256==0:log('quota probe MiB',i*16)
            f.flush();os.fsync(f.fileno())
            check='temporary write'
    info=dict(available=free,file_limit=limit,method=check,verified_bytes=need)
    log(info)
    if not (N/'capacity.json').exists():save(N/'capacity.json',info)
def link(path,headers=None):
    return requests.get('https://huggingface.co/'+path,headers=headers or {},timeout=(12,90),stream=True)
def snapshot():
    authorized()
    if not (N/'capacity.json').exists():quota()
    BASE9.mkdir(parents=True,exist_ok=True)
    path=J/'upstream.json'
    if not path.exists():
        with link(f'api/models/{repo}/revision/{REV9}?blobs=true') as res:
            res.raise_for_status()
            data=res.json()
            assert data['sha']==REV9 and data['id']==repo
            save(path,data)
    meta=get(path)
    assert meta['sha']==REV9 and meta['id']==repo
    files={r['rfilename']:r for r in meta['siblings'] if '/' not in r['rfilename'] and r['rfilename'].endswith(('.json','.safetensors','.jinja','.txt'))}
    assert {'config.json','model.safetensors.index.json','tokenizer.json'}<=files.keys()
    log('resolved',REV9,len(files),'upstream files',sum(x['size'] for x in files.values()))
    def checked(p,r):
        if not p.exists() or p.stat().st_size!=r['size']:return False
        if 'lfs' in r:return digest(p)==r['lfs']['sha256']
        return hashlib.sha1(f"blob {r['size']}\0".encode()+p.read_bytes()).hexdigest()==r['blobId']
    def download(name):
        r=files[name];p=BASE9/name;tmp=BASE9/(name+'.part')
        if p.exists():
            assert checked(p,r)
            return
        for attempt in range(5):
            offset=tmp.stat().st_size if tmp.exists() else 0
            if offset==r['size']:break
            try:
                with link(f'{repo}/resolve/{REV9}/{name}',{'Range':f'bytes={offset}-','Accept-Encoding':'identity'} if offset else {'Accept-Encoding':'identity'}) as res:
                    log('response',name,res.status_code,'start',offset)
                    res.raise_for_status()
                    if offset and res.status_code==200:offset=0
                    if res.status_code==206:assert res.headers['Content-Range'].startswith(f'bytes {offset}-')
                    with tmp.open('ab' if offset else 'wb') as f:
                        for chunk in res.iter_content(2**20):
                            f.write(chunk)
                            if f.tell()//(256*2**20)>offset//(256*2**20):
                                offset=f.tell()
                                log(name,offset,'/',r['size'])
                if tmp.stat().st_size==r['size']:break
            except requests.RequestException as exc:
                log('download retry',name,attempt,type(exc).__name__)
                time.sleep(3*(attempt+1))
        assert checked(tmp,r),name
        tmp.rename(p)
        log('verified',name)
    download('model.safetensors.index.json')
    shards=set(get(BASE9/'model.safetensors.index.json')['weight_map'].values())
    assert len(shards)==4 and shards=={f for f in files if f.endswith('.safetensors')}
    with ThreadPoolExecutor(max_workers=5) as ex:
        list(ex.map(download,sorted(files,key=lambda x:-files[x]['size'])))
    local={name:dict(sha256=digest(BASE9/name),size=r['size'],upstream=r.get('lfs',{}).get('sha256',r['blobId'])) for name,r in files.items()}
    assert all(local[f]['sha256']==local[f]['upstream'] for f in shards)
    save(N/'model.json',dict(model=repo,rev=REV9,files=local,metadata=digest(path)))
    log('verified official snapshot',len(shards),'shards')
if __name__=='__main__':snapshot()
