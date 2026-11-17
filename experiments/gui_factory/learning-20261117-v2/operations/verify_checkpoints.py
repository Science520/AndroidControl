import hashlib,json,pathlib,time
import torch
P=pathlib.Path(__file__).resolve().parents[1]
results=[]
for cp in sorted((P/'runs').glob('*/checkpoint-*')):
 m=json.loads((cp/'manifest.json').read_text())
 for name,h in m['files'].items():assert hashlib.file_digest((cp/name).open('rb'),'sha256').hexdigest()==h
 state=torch.load(cp/'state.pt',map_location='cpu',weights_only=False)
 required={'step','optimizer','scheduler','python_rng','numpy_rng','torch_rng','cuda_rng','tokens','supervised_tokens'};assert required<=set(state)
 assert state['optimizer']['state'] and state['scheduler']['last_epoch']==state['step'];assert len(state['cuda_rng'])==1
 results.append({'checkpoint':str(cp.relative_to(P)),'hashes_verified':True,'step':state['step'],'scheduler_step':state['scheduler']['last_epoch'],'optimizer_states':len(state['optimizer']['state']),'cuda_rng_states':len(state['cuda_rng']),'python_numpy_torch_rng_present':True});print(time.strftime('%FT%TZ',time.gmtime()),results[-1],flush=True)
(P/'release/checkpoint_verification.json').write_text(json.dumps(results,indent=2)+'\n')
