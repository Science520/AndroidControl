from fetch8 import *
from safetensors import safe_open
def verify():
    root=folder/'smol'
    files=json.load(open(folder/'www.modelscope.cn.meta'))['Data']['Files']
    table={}
    for f in files:
        k=f['Path']
        if not k.endswith(('.json','.txt','.safetensors')):continue
        p=root/k
        assert p.stat().st_size==f['Size']
        with p.open('rb') as handle:assert hashlib.file_digest(handle,'sha256').hexdigest()==f['Sha256'],k
        table[k]=f['Sha256']
    ix=json.load(open(root/'model.safetensors.index.json'))['weight_map']
    for file in set(ix.values()):
        with safe_open(root/file,framework='np') as m:assert set(m.keys())=={k for k,v in ix.items() if v==file}
    assert len(table)==15
    print('verified',len(table),'files',len(ix),'tensors',flush=True)
    return table
if __name__=='__main__':
    verify()
