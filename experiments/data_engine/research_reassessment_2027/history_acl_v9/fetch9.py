"""Download immutable assets by digest. No custom code. Only direct TLS connections."""
import concurrent.futures as cf,hashlib,json,subprocess,time,os
from pathlib import Path
W=Path(__file__).resolve().parent
base=W/'private/net'
repos={'glm':'ZhipuAI/GLM-4.1V-9B-Thinking','gemma':'google/gemma-4-E4B-it'}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def assets():
    for name,repo in repos.items():
        for r in json.loads((base/f'{name}.ms.json').read_bytes())['Data']['Files']:
            k=r['Path']
            if k.endswith(('.json','.jinja','.safetensors')) or k=='README.md':
                assert Path(k).name==k and len(r['Sha256'])==64
                yield name,k,repo,r['Size'],r['Sha256'],r['Revision']
def fetch(x):
    name,k,repo,n,h,rev=x
    dest=base/name/k
    dest.parent.mkdir(exist_ok=True)
    if dest.exists():
        assert dest.stat().st_size==n and digest(dest)==h
        return
    part=dest.with_suffix(dest.suffix+'.part')
    for i in range(5):
        url=f'https://www.modelscope.cn/models/{repo}/resolve/{rev if i==0 else "master"}/{k}'
        print(time.ctime(),name,k,n,'attempt',i+1,flush=True)
        rc=subprocess.run(['curl','--noproxy','*','--proto','=https','-fsSL','--connect-timeout','12',
                           '--max-time','5400','--speed-limit','16384','--speed-time','90','-C','-','-o',part,url]).returncode
        if part.exists() and part.stat().st_size==n:
            if digest(part)!=h:raise ValueError((name,k,'digest'))
            part.replace(dest)
            print(time.ctime(),name,k,'verified',flush=True)
            return
        if rc==33 and part.exists():part.replace(part.with_suffix('.incomplete'))
        time.sleep(2**i)
    raise RuntimeError((name,k))
if __name__=='__main__':
    os.umask(0o077)
    assert subprocess.check_output(['git','show','HEAD:experiments/data_engine/research_reassessment_2027/history_acl_v9/AUTHORIZATION.md'],cwd=W)==(W/'AUTHORIZATION.md').read_bytes()
    jobs=sorted(assets(),key=lambda x:x[3])
    pin=W/'assets9.json'
    assert json.loads(pin.read_bytes())==[list(x) for x in jobs]
    with cf.ThreadPoolExecutor(5) as pool:list(pool.map(fetch,jobs))
    print('All pinned model assets verified')
