"""Materialize only the approved SmolVLM2 assets over direct HTTPS."""
import json,hashlib,time,subprocess,concurrent.futures
from pathlib import Path
folder=Path(__file__).resolve().parent/'private'
repo='HuggingFaceTB/SmolVLM2-2.2B-Instruct'
def download(x):
    name=x['Path']
    assert Path(name).name==name
    target=folder/'smol'/name
    tmp=target.with_suffix(target.suffix+'.part')
    if target.exists():return
    urls=[f"https://www.modelscope.cn/models/{repo}/resolve/master/{name}",f"https://hf-mirror.com/{repo}/resolve/main/{name}"]
    for url in urls:
        print(time.ctime(),name,x['Size'],url.split('/')[2],flush=True)
        r=subprocess.run(['curl','--noproxy','*','--proto','=https','-fLsS','--connect-timeout','10','--max-time','1800','--speed-limit','8192','--speed-time','60','--retry','3','-C','-','-o',tmp,url])
        if not r.returncode and tmp.stat().st_size==x['Size']:
            with tmp.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==x['Sha256'],name
            tmp.rename(target)
            print(time.ctime(),name,'verified',flush=True)
            return
    raise RuntimeError(name)
if __name__=='__main__':
    files=json.load(open(folder/'www.modelscope.cn.meta'))['Data']['Files']
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        list(pool.map(download,[z for z in files if z['Path'].endswith(('.json','.txt','.safetensors'))]))
    print('complete')
