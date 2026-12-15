from sources import *
names='2010.14876 2203.12221 1511.03643 2608.14132 2609.28586 1911.08731 2503.16465 2608.07183'.split()
urls.update({k:'https://arxiv.org/pdf/'+k for k in names})
with concurrent.futures.ThreadPoolExecutor(8) as pool:Path('background.json').write_text(json.dumps(list(filter(None,pool.map(get,names))),indent=1))
