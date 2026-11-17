"""Exact cosine retrieval over the frozen pilot index; scores are uncalibrated."""
import argparse,json
import numpy as np
from sklearn.neighbors import NearestNeighbors
from common import *
ap=argparse.ArgumentParser();ap.add_argument('--source-id',required=True);ap.add_argument('--top-k',type=int,default=5);a=ap.parse_args();p=BASE/'runs/relations_v1/embedding_index';meta=json.loads((p/'index.json').read_text());ids=meta['source_ids'];i=ids.index(a.source_id);matrix=np.load(p/'vectors.npy',mmap_mode='r');idx=NearestNeighbors(n_neighbors=min(len(ids),max(1,a.top_k)+1),metric='cosine').fit(matrix);dist,nn=idx.kneighbors(matrix[i:i+1]);print(json.dumps([{'source_id':ids[int(j)],'cosine_similarity':float(1-d),'interpretation':'candidate visual similarity only'} for d,j in zip(dist[0],nn[0]) if j!=i][:a.top_k],indent=2))
