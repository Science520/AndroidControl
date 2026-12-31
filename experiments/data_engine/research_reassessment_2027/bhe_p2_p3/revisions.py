"""Release only aggregate model asset commitments."""
from study import *
def inventory():
    pins=read(D/'pins');mods=read(D/'models')
    result={}
    for m,d in MODELS.items():
        base=os.path.relpath(d,A)
        assets=sorted((Path(k).name,v) for k,v in pins.items() if k.startswith(base+'/') and k.endswith('.safetensors'))
        assert len(assets)==dict(e=1,t=7,g=4,q=2)[m]
        result[m]=dict(shards=len(assets),base_commitment=sha(dump(assets)),weights_commitment=sha(dump(sorted(v['weight'] for k,v in mods.items() if k.startswith(m)))))
    put(O/'model_commitments.json',result)
if __name__=='__main__':inventory()
