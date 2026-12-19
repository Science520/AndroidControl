from acquire import *
import requests
for f,url,n,tag in jobs('tars'):
    if n>2**26 or f.exists():continue
    client=requests.Session();client.trust_env=False
    for attempt in range(5):
        try:
            r=client.get(url,timeout=80)
            if r.ok and len(r.content)==n:
                h=hashlib.sha256(r.content) if len(tag)==64 else hashlib.sha1(f'blob {n}\0'.encode()+r.content)
                assert h.hexdigest()==tag
                if not f.exists():f.write_bytes(r.content)
                print('verified',f.name);break
        except requests.RequestException:time.sleep(5)
