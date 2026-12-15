from sources import *
names='2609.01836 2608.27146 2610.04975 2511.09127 2410.06369 2605.19192'.split()
urls.update({n:'https://arxiv.org/pdf/'+n for n in names})
for m in ['Qwen/Qwen3-VL-8B-Instruct','ByteDance-Seed/UI-TARS-1.5-7B','Qwen/Qwen3-VL-4B-Instruct']:
 k=m.split('/')[1]+'.meta';urls[k]='https://huggingface.co/api/models/'+m;names.append(k)
with concurrent.futures.ThreadPoolExecutor(10) as pool:Path('extra.json').write_text(json.dumps(list(filter(None,pool.map(get,names))),indent=1))
