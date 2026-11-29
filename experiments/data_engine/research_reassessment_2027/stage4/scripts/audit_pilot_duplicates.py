"""Cross-dataset/within-pilot image comparison; exact RGB and existing dHash receipts only."""
import json,pathlib,collections,logging
import numpy as np
H=pathlib.Path(__file__).resolve().parents[1]
logging.basicConfig(level=logging.INFO,format='%(asctime)s %(message)s')
load=lambda p:[json.loads(x) for x in p.read_text().splitlines() if x.strip()]
rows=load(H/'data/originals.jsonl');cache={r['path']:r for r in load(H/'audit/image_cache.jsonl')}
pop=np.array([int(i).bit_count() for i in range(256)],dtype=np.uint8);pairs=[];allpairs=[]
for i,a in enumerate(rows):
    candidates=rows[i+1:]
    if not candidates:continue
    bits=np.array([cache[b['screenshot']]['dhash'] for b in candidates],dtype=np.uint64)
    dist=pop[np.bitwise_xor(bits,np.array(cache[a['screenshot']]['dhash'],dtype=np.uint64)).view(np.uint8)].reshape(len(candidates),32).sum(1)
    for k in np.flatnonzero(dist<=2):
        b=candidates[k];v={'a':a['source_id'],'b':b['source_id'],'dataset_a':a['dataset_id'],'dataset_b':b['dataset_id'],'split_a':a['audit_split'],'split_b':b['audit_split'],'hamming':int(dist[k]),'pixel_equal':cache[a['screenshot']]['pixel_sha256']==cache[b['screenshot']]['pixel_sha256']};allpairs.append(v)
        if a['audit_split']!=b['audit_split']:pairs.append(v)
result={'groups':len(rows),'near_pairs_all_splits':len(allpairs),'near_cross_split_pairs':len(pairs),'exact_cross_split_pairs':sum(x['pixel_equal'] for x in pairs),'cross_dataset_near_cross_split_pairs':sum(x['dataset_a']!=x['dataset_b'] for x in pairs),'pairs':pairs}
(H/'audit/pilot_duplicate_audit.json').write_text(json.dumps(result,indent=2)+'\n')
with (H/'audit/pilot_near_pairs.jsonl').open('w') as f:
    for v in allpairs:f.write(json.dumps(v)+'\n')
logging.info('Pilot duplicate results: %s',{k:v for k,v in result.items() if k!='pairs'})
assert not pairs,'Cross-split near match requires quarantine before release'
