from pathlib import Path
import json,hashlib,base64,google_crc32c,time
p=Path(__file__).resolve().parent
items=[i for i in json.load((p/'listing.json').open())['items'] if '-of-00020' in i['name']]
assert len(items)==20
done={}
for item in items:
 name=Path(item['name']).name
 archive=json.load((p/'../../../v2/acquisition'/(name+'.json')).open())
 assert item['generation']==archive['generation'] and item['md5Hash']==archive['md5_b64'] and item['crc32c']==archive['crc32c_b64']
 f=p/'original'/name
 if not f.exists():continue
 assert f.stat().st_size==int(item['size'])
 h=hashlib.sha256();md=hashlib.md5();crc=google_crc32c.Checksum()
 with f.open('rb') as stream:
  for part in iter(lambda:stream.read(4194304),b''):
   h.update(part);md.update(part);crc.update(part)
 assert h.hexdigest()==archive['sha256']
 assert base64.b64encode(md.digest()).decode()==item['md5Hash']
 assert base64.b64encode(crc.digest()).decode()==item['crc32c']
 done[name]=dict(size=f.stat().st_size,generation=item['generation'],sha256=h.hexdigest(),md5=item['md5Hash'],crc32c=item['crc32c'])
 print(time.ctime(),name,'verified',flush=True)
print('verified',len(done),'bytes',sum(d['size'] for d in done.values()))
if len(done)==20:
 dest=p/'verified.json'
 if dest.exists():assert json.load(dest.open())==done
 else:dest.open('x').write(json.dumps(done,indent=2))
