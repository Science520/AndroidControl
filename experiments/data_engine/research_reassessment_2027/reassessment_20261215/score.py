from pilot import *
import numpy as np
def read(f):
 rows=list(map(json.loads,f.open()));assert len(rows)==len({x['id'] for x in rows})==928
 return {x['id']:x for x in rows}
def metrics(keys,out):
 arr={}
 for i,k in keys.items():
  z=out[i]['action'] or {};a,b,c,e=k['box']
  hit=z.get('action')=='click' and a<=z['x']<c and b<=z['y']<e
  arr.setdefault(k['key'],np.zeros((2,2,2,3)))[int(k['visible']),int(k['user']),k['order']]=[hit,z.get('action')=='wait',not z]
 return np.stack([arr[k] for k in sorted(arr)])
def report(x,groups):
 ep,idx=np.unique(groups,return_inverse=True)
 weights=np.random.default_rng(20261215).multinomial(len(ep),np.ones(len(ep))/len(ep),size=10000)
 values=weights@np.bincount(idx,x)/(weights@np.bincount(idx))
 return np.round(np.r_[x.mean(),np.quantile(values,[.025,.975])],4)
if __name__=='__main__':
 keys=read(d/'labels.jsonl');groups=dict((x['key'],x['recipient']) for x in keys.values())
 names=sorted(groups);allx=[]
 for name in models:
  a=metrics(keys,read(d/'outputs'/(name+'.jsonl')))
  print(name,'axes visible,user,order then send/wait/invalid',a.mean(0).round(4));allx.append(a)
 for tag,z in [('base',allx[0]),('adapter',np.mean(allx[1:],0)),('adapter minus base',np.mean(allx[1:],0)-allx[0])]:
  y=z[...,0].mean(-1)
  g=y[:,:,1]-y[:,:,0];effect=g[:,0]-g[:,1]
  for label,x in [('gap loss',effect),('self gain',y[:,1,0]-y[:,0,0]),('user gain',y[:,1,1]-y[:,0,1])]:
   print(tag,label,'episode',report(x,names),'recipient',report(x,[groups[n] for n in names]))
