"""Direct HTTPS only. Check the exact bytes of the pinned fourth LFS object."""
from official import *
from concurrent.futures import ThreadPoolExecutor
import time
def run(host):
    label='model.safetensors-00004-of-00004.safetensors'
    start=time.monotonic()
    with requests.Session() as c:
        c.trust_env=False
        try:
            with c.get(f'https://{host}/{repo}/resolve/{REV9}/{label}',headers={'Range':'bytes=0-4194303','Accept-Encoding':'identity'},stream=True,timeout=(10,22)) as r:
                log(host,r.status_code,'range',r.headers.get('Content-Range'),round(time.monotonic()-start,2))
                if r.status_code!=206:return
                buf=r.content
                with (BASE9/(label+'.part')).open('rb') as f:assert f.read(len(buf))==buf
                log(host,len(buf),'prefix exact',round(time.monotonic()-start,2),'seconds')
        except requests.RequestException as e:log(host,type(e).__name__,str(e).split('url:')[0][:124])
if __name__=='__main__':
    authorized()
    with ThreadPoolExecutor(max_workers=2) as pool:list(pool.map(run,['huggingface.co','hf-mirror.com']))
