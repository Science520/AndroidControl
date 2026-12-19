from score4 import *
if __name__=='__main__':
    from transformers import AutoTokenizer,GenerationConfig
    d=Q/sys.argv[1];which=sys.argv[2];path=base_path(which)
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True)
    from family import stops
    e=stops(which,tok)
    ends=set(e if type(e)==list else [e])
    if which=='q':
        class QDecode:
            def __init__(self,tokenizer):self.tokenizer=tokenizer
            def decode(self,seq,**kw):return self.tokenizer.decode(seq[:-1] if seq[-1] in ends else seq,skip_special_tokens=False)
        tok=QDecode(tok)
    assert read(d/'audit.json')['success']
    for j in sorted(d.glob('acl5_*')):
        if read(d/'launch.json')['tasks'][j.name]['base']!=which:continue
        assert read(j/'checked.json')['outputs']==digest(j/'outputs')
        m=scored(j,data_path(which)/'gate',[x for _,x in dev()],read(V.parent/'history_format_v2/private/C.gold'),tok,ends)
        g=gate(m);put(W/(j.name+'.gate.json'),g,True)
        print(j.name,g)
