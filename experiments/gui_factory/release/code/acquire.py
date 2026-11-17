import hashlib,json,requests,shutil
from common import *
meta=json.loads((BASE/'datasets/discovery/Yuxiang007--AMEX/metadata.json').read_text());repo=meta['id'];rev=meta['sha'];out=BASE/'datasets/amex_sample'/rev
assert not (out/'manifest.json').exists(),'already immutable; use verified existing import'
files=[f for f in meta['siblings'] if f['rfilename'].startswith('sample/')];budget=128*1024**2;required=sum(f['size'] for f in files);assert 0<required<budget
assert shutil.disk_usage(BASE).free>2*1024**3
out.mkdir(parents=True,exist_ok=True);save(out/'download_plan.json',{'repo':repo,'revision':rev,'budget_bytes':budget,'expected_bytes':required,'selection':'all publisher sample/ files; no model outputs used','quota':'checked; tool unavailable; bounded sample only','license':'CC-BY-4.0','files':files})
received=[]
for i,f in enumerate(files):
 path=out/f['rfilename'];path.parent.mkdir(parents=True,exist_ok=True);url=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{f["rfilename"]}'
 if not path.exists():
  rr=requests.get(url,stream=True,timeout=(20,90));rr.raise_for_status();tmp=path.with_suffix(path.suffix+'.part');n=0
  with tmp.open('wb') as dest:
   for chunk in rr.iter_content(1024**2):
    n+=len(chunk)
    if n>f['size']:raise ValueError('remote file exceeded declared size')
    dest.write(chunk)
  assert n==f['size'];tmp.rename(path)
 raw=path.read_bytes();h=sha(path);assert len(raw)==f['size']
 if f.get('lfs'):assert h==f['lfs']['sha256']
 else:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==f['blobId']
 received.append({'url':url,'path':str(path.relative_to(out)),'bytes':len(raw),'sha256':h,'publisher_checksum_verified':True});log(f'AMEX sample file {i+1}/{len(files)} verified')
shutil.copyfile(BASE/'datasets/discovery/Yuxiang007--AMEX/README.md',out/'SOURCE_README.md');save(out/'downloads.json',received);seal(out,{'dataset':'AMEX','scope':'publisher sample only','revision':rev,'license':'CC-BY-4.0','source':'https://huggingface.co/datasets/Yuxiang007/AMEX','downloaded_bytes':required});log(f'Complete: {required} bytes downloaded, {len(files)} verified source files')
