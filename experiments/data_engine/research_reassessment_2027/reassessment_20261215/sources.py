from pathlib import Path
import requests,hashlib,json,concurrent.futures,re,time,fitz
dest=Path('/tmp/reassess20261215');dest.mkdir(exist_ok=True)
urls={n:'https://arxiv.org/pdf/'+n for n in '2406.08451 2406.03679 2403.02713 2405.14573 2410.24024 1905.11979 2402.03271 2309.15817 2412.18645 2208.02814 2006.06779 2107.13916 2305.18290 2310.07819 2511.21631 2509.07553 2604.05477 2604.09155 2605.01208 2605.19192 2606.28733 2607.01236 2609.03438 2609.32255 2610.34735 2510.18488 2512.19432 2503.16465 2503.24180'.split()}
urls.update({k:'https://aclanthology.org/'+v+'.pdf' for k,v in [('mid','2026.emnlp-main.1236'),('inquire','2026.acl-long.1487')]})
for m in ['Qwen/Qwen3-VL-8B-Instruct','ByteDance-Seed/UI-TARS-1.5-7B','Qwen/Qwen3-VL-4B-Instruct','Qwen/Qwen2.5-VL-3B-Instruct']:
 for name,url in [('metadata','https://huggingface.co/api/models/'+m+'?blobs=true'),('card','https://huggingface.co/'+m+'/raw/main/README.md'),('config','https://huggingface.co/'+m+'/raw/main/config.json')]:
  urls[m.split('/')[1]+'.'+name]=url
def get(k):
 try:
  src=dest/k
  if not src.exists():
   r=requests.get(urls[k],timeout=35);r.raise_for_status();src.write_bytes(r.content)
  b=src.read_bytes()
  if b.startswith(b'%PDF'):
   doc=fitz.open(stream=b,filetype='pdf');s='\n'.join(x.get_text() for x in doc);(dest/(k+'.txt')).write_text(s)
   print(k,len(doc),' '.join(s.split())[:80])
  elif k.endswith('metadata'):
   j=json.loads(b);print(k,j['sha'],j.get('safetensors'),sum(x.get('size',0) for x in j['siblings'] if x['rfilename'].endswith('safetensors')))
  else: print(k,len(b))
  return [k,urls[k],hashlib.sha256(b).hexdigest()]
 except Exception as e:print(k,repr(e))
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(6) as pool:
  Path('external.json').write_text(json.dumps(list(filter(None,pool.map(get,urls))),indent=1))
