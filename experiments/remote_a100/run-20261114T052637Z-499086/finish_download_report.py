from pathlib import Path
from datetime import datetime,timezone
import json,os,time,hashlib,subprocess,sys,importlib.metadata
out=Path(__file__).resolve().parent; root=Path.cwd(); dest=root/'experiments/remote_a100/runtime/models'
def now(): return datetime.now(timezone.utc).isoformat()
def save(name,obj):
    with (out/name).open('x') as f: json.dump(obj,f,indent=2); f.write('\n')
def write(name,txt):
    with (out/name).open('x') as f: f.write(txt)
def sha(p):
    with Path(p).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
print(now(),'Waiting for the exact Qwen-only transfer attempt; no automatic retry on any failure',flush=True)
while not (out/'download.exit').exists():
    time.sleep(30)
    print(now(),'Download completion receipt pending',flush=True)
exit_code=int((out/'download.exit').read_text().strip())
attempts=list((out/'attempts').glob('download-*.json')); assert len(attempts)==1
attempt=json.loads(attempts[0].read_text()); save('model_download_manifest.json',attempt)
print(now(),'Transfer exit',exit_code,'status',attempt['status'],flush=True)
v=os.statvfs(dest); commands=[]
for args in [['df','-h',str(dest)],['df','-i',str(dest)],['du','-x','-B1','--max-depth=1',str(root.parent)]]:
    p=subprocess.run(args,text=True,capture_output=True); commands.append({'command':args,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
after={'at':now(),'quota':'unknown','filesystem_available_bytes':v.f_bavail*v.f_frsize,'available_inodes':v.f_favail,'destination':str(dest),'commands':commands}
save('storage_after.json',after)
packages={}
for name in ['huggingface_hub','httpx2','brotli','Brotli','PyYAML','filelock','pytest']:
    try: packages[name]=importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError: packages[name]=None
save('download_environment.json',{'python':sys.version,'executable':sys.executable,'packages':packages,'http_accept_encoding':'identity','CUDA_VISIBLE_DEVICES':os.environ.get('CUDA_VISIBLE_DEVICES'),'policy':'quota unknown explicitly authorized by user; storage failures halt without retry or deletion'})
success=exit_code==0 and attempt['status']=='verified_all'; model=attempt['models'][0]
if success:
    target=Path(model['local_path']); receipt=json.loads((target/'VERIFIED.json').read_text())
    assert model['id']=='qwen25_vl_3b' and receipt['revision']=='66285546d2b821cf421d4f5eb2576359d3770cd3'
    assert receipt['repo_id']=='Qwen/Qwen2.5-VL-3B-Instruct'
    assert len(receipt['files'])==len(model['files'])
    for actual,expected in zip(receipt['files'],model['files']):
        assert actual['path']==expected['path'] and actual['bytes']==expected['bytes']
        assert (target/actual['path']).stat().st_size==actual['bytes']
        if expected['sha256']: assert actual['sha256']==expected['sha256']
        assert actual['git_blob']==expected['git_blob']
    assert not target.with_name(target.name+'.partial').exists()
    receipt_sha=sha(target/'VERIFIED.json')
    save('verified_model_receipt.json',receipt)
    write('SHA256SUMS',''.join(f"{f['sha256']}  {f['path']}\n" for f in receipt['files']))
    result={'at':now(),'status':'qwen3b_verified','model_path':str(target),'revision':receipt['revision'],'repository':receipt['repo_id'],'verified_files':len(receipt['files']),'verified_bytes':sum(f['bytes'] for f in receipt['files']),'verification_manifest_sha256':receipt_sha,'quota':'unknown','filesystem_remaining_bytes':after['filesystem_available_bytes'],'other_models_started':False,'model_loading_smoke_test':'not_run','inference_started':False,'training_started':False,'gpu_processes_changed':False}
    save('run_status.json',result)
    verify_text=f'''# Qwen 3B download and verification complete

Repository `{receipt['repo_id']}`, pinned revision `{receipt['revision']}`.

Verified snapshot: `{target}`.

{len(receipt['files'])} files, {result['verified_bytes']:,} bytes. Every selected LFS file matches its upstream SHA256, and every selected ordinary repository file matches its upstream Git blob hash. SHA256 was calculated for every file. The downloader verified these bytes before atomically renaming the resumable partial directory to the final snapshot. Receipt/file sizes and upstream bindings were checked again for this report; no second full weight read was required.

Verification receipt SHA256: `{receipt_sha}`. Per-file hashes are in `SHA256SUMS`, `verified_model_receipt.json` and the snapshot's VERIFIED.json. No existing verified snapshot was overwritten. Native Hub .cache transfer metadata remains alongside the snapshot for provenance.

No quota/ENOSPC error occurred during the successful attempt. Shared filesystem remaining space is {after['filesystem_available_bytes']:,} bytes ({after['filesystem_available_bytes']/1024**4:.2f} TiB); available inodes {after['available_inodes']:,}. Personal quota remains **unknown**. Actual write/capacity/inode checks passed under the user's revised execution policy, which supersedes the old quota-attestation-only gate. Existing data and failed attempts are preserved.

No model-loading, native-processor or inference smoke test has run yet. Other models were not started: the previously requested Qwen loading smoke test still precedes the next model transfer. Sufficient shared space remains for the other pinned repositories plus 10 GiB reserve, but the actual quota is unknown and must continue to be monitored during future transfers.
'''
else:
    result={'at':now(),'status':'download_stopped','exit_code':exit_code,'attempt_status':attempt['status'],'reason':attempt.get('reason'),'storage_error':attempt.get('storage_error'),'quota':'unknown','partials_preserved':True,'automatic_retry':False,'other_models_started':False}
    save('run_status.json',result)
    verify_text=f"# Qwen download stopped\n\nExit {exit_code}; status {attempt['status']}; reason {attempt.get('reason')}. No automatic retry, deletion or next-model transfer occurred. Partial files and all logs remain in place. No model verification success is claimed. Actual remaining shared bytes {after['filesystem_available_bytes']:,}; quota unknown.\n"
write('model_verification_report.md',verify_text)
write('storage_report.md',f'''# Actual Projects-HDD storage checks

Destination: `{dest}` on GPFS cpfs01. Personal/group/fileset quota: **unknown**. The user's revised instruction explicitly permits transfer based on actual destination write access, capacity and inodes; absence of quota tools is not treated as zero storage.

Before: see storage_before.json and timestamped download log (includes write/fsync probe, exact mount, inodes and science directory usage). The production gate requires selected model bytes plus 10 GiB reserve. Existing models/partials were listed before transfer. After: {after['filesystem_available_bytes']:,} bytes shared available ({after['filesystem_available_bytes']/1024**4:.2f} TiB), {after['available_inodes']:,} available inodes; actual science directory usage is in storage_after.json. Shared free space changes also reflect other filesystem users and are not a personal quota measurement.

All model weights and model/package caches/temp paths are under science. CUDA was disabled. The downloader logs allocated/logical model-directory bytes and free bytes/inodes every 15 seconds. Native file transfers are sequential and resumable. Wrapped EDQUOT/ENOSPC and quota-exceeded messages stop the attempt before the next file, preserving partials; no automatic storage-error retry or deletion is performed.

Eight meaningful downloader tests passed, including insufficient capacity/inodes, explicit unknown-quota policy, default attestation policy, pinned hashes, wrapped storage errors and stopping before a second file after quota failure while preserving a partial file. Earlier test-only failures and the HTTP/Brotli client failures remain in their timestamped runs. The client compatibility issue was resolved using the supported Accept-Encoding: identity header, without changing shared or Label Studio environments.
''')
report=verify_text+f'''

## Execution and preserved evidence

Run: `{out.name}`; ac_download persistent window. Logs: `logs/download.log`, exit receipt `download.exit`. Public expected hashes and final status: `model_download_manifest.json`. Storage: `storage_before.json`, `storage_after.json`; exact code snapshot: `code_snapshot/`. Eight downloader tests passed. Two prior test-only failures and two client transfer failures remain preserved in earlier timestamped runs; successful files resumed in place. No genuine jobs, holders or existing tmux sessions were stopped or restarted.

Canonical dataset remains unchanged: checkpoint `6d37189251d73eaa51bd217f6f803b0a7525dfc0a2f108c7bddae7fa9dda36bb`, 19 approved groups / 76 instructions / 15 episodes; Task 2 rejected. No model metrics or training are claimed by this download run.

```bash
cd {root}
/cpfs01/projects-HDD/cfff-a2c078b2901c_HDD/shuhan/.local/bin/tmux attach -t ac_download
tail -n 80 {out}/logs/download.log
cat {out}/download.exit
cat {out}/run_status.json
```
'''
write('REPORT.md',report)
with (root/'PROJECT.md').open('a') as f:
    f.write(f"\n## {now()} — Qwen 3B transfer result\n- **Run:** {out.relative_to(root)}; status {result['status']}, transfer exit {exit_code}. Actual writable GPFS capacity/inodes used under explicit quota-unknown policy; all caches/temp under science.\n- **Model:** pinned Qwen2.5-VL-3B-Instruct revision 66285546d2b821cf421d4f5eb2576359d3770cd3; {'upstream LFS SHA256/Git blob and per-file SHA256 verification succeeded' if success else 'failed transfer preserved; no verification claim'}.\n- **Remaining storage:** {after['filesystem_available_bytes']:,} shared available bytes; personal quota unknown. Other models not started pending Qwen loading smoke test. No CUDA workloads, process signals, model metrics or training. Reports/manifests and previous failed attempts preserved.\n")
files={}
for p in sorted(out.rglob('*')):
    if p.is_file() and 'logs' not in p.relative_to(out).parts and 'test_tmp' not in p.relative_to(out).parts and p.suffix!='.exit' and p.name!='artifact_manifest.json': files[str(p.relative_to(out))]=sha(p)
save('artifact_manifest.json',{'at':now(),'files':files,'scope':'static run artifacts; logs, test scratch and exit receipts retained separately; model weights bound by VERIFIED.json'})
print(now(),'Result report complete:',result['status'],flush=True)
