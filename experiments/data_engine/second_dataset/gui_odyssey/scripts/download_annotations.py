"""Download annotation JSONs for ELIGIBLE episodes only (sealed episodes are never fetched). Resumable; verifies the git blob hash
published by the official Hub API. Content comes from the mirror, the expected hashes from huggingface.co."""
import concurrent.futures, hashlib, json, os, pathlib, sys, time, urllib.request
D = pathlib.Path(__file__).resolve().parents[1]; REV = '61632d0f3f4d51d7e9561ce4f84347dd06b2019d'
MIRROR = f'https://hf-mirror.com/datasets/hflqf88888/GUIOdyssey/resolve/{REV}/annotations/'; API = f'https://huggingface.co/api/datasets/hflqf88888/GUIOdyssey/tree/{REV}/annotations?limit=1000'
direct = urllib.request.build_opener(urllib.request.ProxyHandler({})); viaproxy = urllib.request.build_opener()
lst = D / 'raw/upstream/tree_annotations.json'
if not lst.exists():
    out = []; url = API
    while url:
        r = viaproxy.open(urllib.request.Request(url, headers={'User-Agent': 'curl'}), timeout=120); out += json.loads(r.read()); link = r.headers.get('Link', ''); url = link[link.find('<') + 1:link.find('>')] if 'rel="next"' in link else None
    lst.write_text(json.dumps(out))
exp = {x['path'].split('/')[-1][:-5]: (x['oid'], x['size']) for x in json.loads(lst.read_text()) if x['type'] == 'file'}; print('upstream annotation files', len(exp), flush=True)
elig = json.loads((D / 'eligible_episode_ids.json').read_text()); assert all(e in exp for e in elig)
blob = lambda b: hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest()


def get(e):
    p = D / 'raw/annotations' / f'{e}.json'
    if p.exists() and blob(p.read_bytes()) == exp[e][0]: return e, 'ok'
    for k in range(6):
        try:
            b = direct.open(urllib.request.Request(MIRROR + f'{e}.json', headers={'User-Agent': 'curl'}), timeout=120).read()
            if blob(b) == exp[e][0]:
                tmp = p.with_suffix('.part'); tmp.write_bytes(b); os.replace(tmp, p); return e, 'ok'
        except Exception as err: last = str(err)[:80]
        time.sleep(2 + 3 * k)
    return e, 'FAILED'


with concurrent.futures.ThreadPoolExecutor(8) as ex:
    res = dict(ex.map(get, elig))
bad = [e for e, s in res.items() if s != 'ok']; man = {e: {'git_blob_sha1': exp[e][0], 'bytes': exp[e][1]} for e in elig if res[e] == 'ok'}
(D / 'raw/annotations_manifest.json').write_text(json.dumps({'revision': REV, 'verified': len(man), 'failed': bad, 'files': man})); print('annotations verified', len(man), 'failed', len(bad), flush=True); sys.exit(1 if bad else 0)
