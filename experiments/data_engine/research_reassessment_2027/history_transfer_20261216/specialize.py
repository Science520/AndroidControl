"""Bind the 9B processor's required modality IDs. Keep the frozen study files unchanged."""
from design import *
import difflib
def generate():
    check_old()
    assert get(N/'gate_A.json')['pass']
    diff=[]
    def derive(old,new,edits):
        original=(N/old).read_text()
        text=original
        for before,after,count in edits:
            assert text.count(before)==count,(old,before,text.count(before))
            text=text.replace(before,after)
        p=N/new
        if p.exists():assert text==p.read_text()
        else:p.write_text(text)
        diff.extend(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile=old,tofile=new))
    imports=[('from design import *','from design9 import *',1)]
    jobs=[("J/f'{ph}.spec'","jobfile(ph)",1)]
    derive('worker.py','worker9.py',imports+jobs+[
        ("        torch.cuda.synchronize()\n        begin=",'''        if nine:
            # Match the image positions returned by the pinned processor, including left padding.
            mm=proc.create_mm_token_type_ids(ids.tolist())
            batch['mm_token_type_ids']=torch.tensor(mm,dtype=torch.int32,device='cuda')
            assert torch.equal(batch['mm_token_type_ids'].bool(),ids==model.config.image_token_id)
        torch.cuda.synchronize()
        begin=''',1)])
    derive('audit_gpu.py','audit_gpu9.py',imports+jobs)
    derive('launch.sh','launch9.sh',[('in A|dev|B3|B9)','in dev|B9)',1),('audit_gpu.py','audit_gpu9.py',2),('$J/$ph.spec','$J/$ph.mm.spec',1)])
    derive('stats.py','stats9.py',imports+jobs)
    derive('development.py','development9.py',[('from stats import *','from stats9 import *',1)])
    derive('recheck.py','recheck9.py',[('from stats import validated','from stats9 import validated',1),
        ('eos=GenerationConfig.from_pretrained(base,local_files_only=True).eos_token_id',"""from transformers import AutoConfig
    eos=AutoConfig.from_pretrained(base,local_files_only=True).text_config.eos_token_id""",1)])
    from design9 import jobfile,spec as spec9
    for ph in ('dev','B9'):
        s=spec9(ph)
        save(jobfile(ph),s)
        for z in s['jobs']:z['argv'][2]=str(N/'worker.py')
        assert s==get(J/f'{ph}.spec')==spec(ph)
    (N/'modality.diff').write_text(''.join(diff))
    log('9B jobs unchanged except entry point for modality IDs')
if __name__=='__main__':generate()
