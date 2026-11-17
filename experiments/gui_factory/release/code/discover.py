import concurrent.futures,json,requests
from common import *
repos=['Yuxiang007/AMEX','alibabagroup/CMGUI','mllmTeam/MobileViews','UI-MOPD/Uni-GUI-OpenMobile','lgy0404/MemGUI-3K']
def inspect(repo):
 log('Inspecting official dataset metadata '+repo);r=requests.get('https://huggingface.co/api/datasets/'+repo,params={'blobs':'true'},timeout=90);r.raise_for_status();meta=r.json();d=BASE/'datasets/discovery'/repo.replace('/','--');d.mkdir(parents=True,exist_ok=True);save(d/'metadata.json',meta)
 revision=meta['sha'];rr=requests.get(f'https://huggingface.co/datasets/{repo}/raw/{revision}/README.md',timeout=60);rr.raise_for_status();(d/'README.md').write_bytes(rr.content)
 files=meta.get('siblings',[]);result={'repo':repo,'revision':revision,'license':meta.get('cardData',{}).get('license'),'file_count':len(files),'total_bytes':sum(x.get('size',0) for x in files),'files':[x for x in files if x.get('rfilename','').endswith(('.zip','.json','.jsonl','.parquet'))][:18]};save(d/'summary.json',result);log('Metadata saved '+repo);return result
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 for future in concurrent.futures.as_completed([pool.submit(inspect,r) for r in repos]):
  try:results.append(future.result())
  except Exception as e:results.append({'error':str(e)});log('Metadata failure '+str(e))
save(BASE/'datasets/discovery/summary.json',results)
