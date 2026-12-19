"""Anonymous, direct HTTPS only. Fail closed on length/digest mismatch."""
import time,subprocess,hashlib,json,concurrent.futures as cf,sys
from pathlib import Path
N=Path(__file__).resolve().parent/'private/net'
def get(job):
 f,url,n,tag=job
 f.parent.mkdir(parents=True,exist_ok=True)
 tmp=f.with_name(f.name+'.part')
 for i in range(6):
  print(time.ctime(),f.name,i,flush=True)
  if not f.exists() and (not tmp.exists() or tmp.stat().st_size<n):
   rc=subprocess.call(['curl','-q','--noproxy','*','--proto','=https','-sSfL','--connect-timeout','15','--speed-time','65','--speed-limit','5000','--max-time','2000','-C','-','-o',str(tmp),url])
   if rc:
    time.sleep(5*(i+1)); continue
  p=f if f.exists() else tmp
  if p.stat().st_size!=n:continue
  algo={40:'sha1',64:'sha256'}[len(tag)]
  h=hashlib.new(algo)
  if algo=='sha1' and f.suffix!='.zip':h.update(f'blob {n}\0'.encode())
  with p.open('rb') as stream:
   for b in iter(lambda:stream.read(2**22),b''):h.update(b)
  if h.hexdigest()!=tag:
   print('digest mismatch',p.name);return False
  if p==tmp:p.rename(f)
  print(time.ctime(),'verified',f.name,n,flush=True)
  return True
 return False
def jobs(which):
 if which=='android':
  import xml.etree.ElementTree as ET
  for stem in ['android','images']:
   for p in ET.parse(N/(stem+'.xml')).getroot():
    if p.get('path') not in ['platform-tools','emulator','platforms;android-33','system-images;android-33;google_apis;x86_64'] or p.find('channelRef').get('ref')!='channel-0':continue
    for a in p.findall('archives/archive'):
     if a.findtext('host-os') not in (None,'linux'):continue
     name=a.findtext('complete/url')
     yield N/name,'https://dl.google.com/android/repository/'+('sys-img/google_apis/' if stem=='images' else '')+name,int(a.findtext('complete/size')),a.findtext('complete/checksum')
 if which=='gemma':
  for v in json.loads((N/'gemma-3-4b-it.ms').read_bytes())['Data']['Files']:
   k=v['Name']
   if k.startswith('.') or k.endswith('.md'):continue
   yield N/'gemma'/k,'https://modelscope.cn/models/google/gemma-3-4b-it/resolve/'+v['Revision']+'/'+k,v['Size'],v['Sha256']
 if which=='tars':
  u=json.loads((N/'tars-meta').read_bytes())
  assert u['sha']=='683d002dd99d8f95104d31e70391a39348857f4e'
  for v in u['siblings']:
   k=v['rfilename']
   if k.startswith('.') or k.endswith('.md') or '/' in k:continue
   yield N/'tars'/k,'https://hf-mirror.com/'+u['id']+'/resolve/'+u['sha']+'/'+k,v['size'],v.get('lfs',{}).get('sha256',v['blobId'])
if __name__=='__main__':
 with cf.ThreadPoolExecutor(5) as pool:
  ok=list(pool.map(get,jobs(sys.argv[1])))
 assert ok and all(ok)
 print('PASS',len(ok))
