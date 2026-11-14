"""Pinned, resumable local snapshots. Public metadata may be read without quota.
Weight transfer uses either quota evidence or an explicitly authorized filesystem gate.
Unknown quota remains unknown; storage failures preserve resumable partial files.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import uuid
import errno
import threading
import traceback

import yaml
from filelock import FileLock
from huggingface_hub import HfApi, hf_hub_download

ORDER = ('qwen25_vl_3b', 'qwen25_vl_7b', 'smolvlm2_2p2b', 'uitars15_7b')

def log(stage, **values):
    print(json.dumps({'at': datetime.now(timezone.utc).isoformat(), 'stage': stage, **values}), flush=True)

def write(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2); f.write('\n')

def sha(path, git=False):
    h = hashlib.sha1() if git else hashlib.sha256()
    if git: h.update(f'blob {path.stat().st_size}\0'.encode())
    with path.open('rb') as f:
        for b in iter(lambda: f.read(8*1024*1024), b''): h.update(b)
    return h.hexdigest()

def safe_file(root, name):
    p=(root/name).resolve()
    if not p.is_relative_to(root.resolve()) or p == root.resolve():
        raise ValueError('repository path escapes local destination')
    return p

def metadata(model):
    if not re.fullmatch(r'[a-f0-9]{40}', model['revision']):
        raise ValueError('model revision must be a full immutable commit hash')
    info=HfApi(token=False).model_info(model['repo_id'],revision=model['revision'],files_metadata=True)
    if info.sha != model['revision']: raise ValueError('remote revision mismatch')
    entries=[]
    for item in info.siblings:
        name=item.rfilename
        # Native safetensors and processor/tokenizer/configuration assets, licenses.
        if not (name.endswith(('.safetensors','.json','.txt','.model','.tiktoken','.jinja','.md')) or Path(name).name.upper().startswith(('LICENSE','NOTICE'))):
            continue
        if item.size is None: raise ValueError('missing file size')
        lfs=item.lfs
        entries.append({'path':name,'bytes':item.size,'sha256':lfs.sha256 if lfs else None,'git_blob':item.blob_id if not lfs else None})
    if not any(e['path'].endswith('.safetensors') for e in entries): raise ValueError('no safetensors weights')
    if any(e['sha256'] is None for e in entries if e['path'].endswith('.safetensors')): raise ValueError('missing pinned weight SHA256')
    card=info.card_data.to_dict() if info.card_data else {}
    return {'id':model['id'],'repo_id':model['repo_id'],'revision':info.sha,'gated':info.gated,'private':info.private,
            'license':card.get('license'),'license_name':card.get('license_name'),'license_link':card.get('license_link'),
            'metadata_url':f"https://huggingface.co/api/models/{model['repo_id']}/revision/{info.sha}",
            'files':entries,'total_bytes':sum(e['bytes'] for e in entries)}

def verify(root, entries):
    checked=[]
    for e in entries:
        p=safe_file(root,e['path'])
        if not p.is_file() or p.stat().st_size != e['bytes']: raise ValueError('missing file or size mismatch: '+e['path'])
        digest=sha(p)
        if e['sha256'] and digest != e['sha256']: raise ValueError('SHA256 mismatch: '+e['path'])
        if e['git_blob'] and sha(p,git=True) != e['git_blob']: raise ValueError('Git blob mismatch: '+e['path'])
        if not e['sha256'] and not e['git_blob']: raise ValueError('missing upstream integrity binding')
        checked.append({**e,'sha256':digest})
        log('file_verified',path=e['path'],bytes=e['bytes'])
    return checked

def storage_gate(destination, remaining_bytes, attestation, allow_unknown_quota=False):
    if allow_unknown_quota:
        needed=remaining_bytes+10*1024**3
        space=shutil.disk_usage(destination)
        stat=os.statvfs(destination)
        if space.free < needed:
            raise ValueError('insufficient filesystem space including 10 GiB reserve')
        if stat.f_favail == 0:
            raise ValueError('No space left on device: no available inodes')
        probe=destination/('.write-probe-'+uuid.uuid4().hex)
        with probe.open('xb') as f:
            f.write(b'AndroidControl storage probe\n'); f.flush(); os.fsync(f.fileno())
        probe.unlink()  # Only our unique probe; never existing data.
        return {'policy':'user_authorized_filesystem_capacity_with_quota_unknown',
                'quota':'unknown','required_bytes_with_reserve':needed,
                'filesystem_available_bytes':space.free,'available_inodes':stat.f_favail,
                'write_probe':'passed'}
    if not attestation: raise ValueError('blocked_storage_quota_unconfirmed')
    quota=json.loads(Path(attestation).read_text())
    if quota.get('confirmed_by') not in ('user','cluster_administrator') or not quota.get('evidence'):
        raise ValueError('quota requires user or administrator evidence')
    observed=datetime.fromisoformat(quota['observed_at'])
    if observed.tzinfo is None or not 0 <= (datetime.now(timezone.utc)-observed).total_seconds() <= 86400:
        raise ValueError('quota attestation must be timezone-aware and at most one day old')
    if Path(quota['destination']).resolve() != destination.resolve(): raise ValueError('quota destination mismatch')
    needed=remaining_bytes+10*1024**3
    if min(quota['available_bytes'],shutil.disk_usage(destination).free) < needed:
        raise ValueError('insufficient confirmed space including 10 GiB reserve')
    return {'required_bytes_with_reserve':needed,'quota_attestation':quota}

def storage_error(exc):
    """Classify wrapped OS/network storage failures without leaking request URLs."""
    seen=set()
    while exc is not None and id(exc) not in seen:
        seen.add(id(exc))
        if getattr(exc,'errno',None)==errno.EDQUOT:
            return 'disk quota exceeded'
        if getattr(exc,'errno',None)==errno.ENOSPC:
            return 'No space left on device'
        message=str(exc).lower()
        if 'quota exceeded' in message or 'disk quota exceeded' in message:
            return 'disk quota exceeded'
        if 'no space left on device' in message:
            return 'No space left on device'
        exc=exc.__cause__ or exc.__context__
    return None


def storage_sample(destination):
    stat=os.statvfs(destination)
    allocated=0; logical=0; files=0
    for p in destination.rglob('*'):
        try:
            if p.is_file():
                st=p.stat(); allocated+=st.st_blocks*512; logical+=st.st_size; files+=1
        except FileNotFoundError:
            pass  # A resumable file may be renamed while observing it.
    return {'filesystem_available_bytes':stat.f_bavail*stat.f_frsize,
            'available_inodes':stat.f_favail,'model_directory_allocated_bytes':allocated,
            'model_directory_logical_bytes':logical,'model_directory_files':files}


def monitor_storage(destination, stopped):
    while not stopped.wait(15):
        try: log('storage_monitor',**storage_sample(destination))
        except OSError as exc: log('storage_monitor_error',error_type=type(exc).__name__)


def download_files(rec, staging):
    # Serial native Hub transfers stop before another file is requested if any
    # quota/space error propagates. Hub .incomplete files are retained for resume.
    for entry in rec['files']:
        safe_file(staging,entry['path'])
        log('file_download',model=rec['id'],path=entry['path'],bytes=entry['bytes'])
        hf_hub_download(repo_id=rec['repo_id'],revision=rec['revision'],
                        filename=entry['path'],local_dir=staging,token=False,
                        headers={'Accept-Encoding':'identity'})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--models',type=Path,required=True)
    p.add_argument('--destination',type=Path,required=True)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--metadata-only',action='store_true')
    p.add_argument('--quota-attestation',type=Path)
    p.add_argument('--allow-unknown-quota',action='store_true',help='Explicit user authorization: require writable filesystem capacity plus reserve, record quota unknown')
    a=p.parse_args()
    if not a.destination.is_absolute(): p.error('destination must be an absolute local path')
    a.destination.mkdir(parents=True,exist_ok=True)
    a.run.mkdir(parents=True,exist_ok=True)
    attempt=a.run/('download-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]+'.json')
    models=yaml.safe_load(a.models.read_text())['models']
    models.sort(key=lambda m:ORDER.index(m['id']))
    report={'created_at':datetime.now(timezone.utc).isoformat(),'status':'started','models':[]}
    exit_code=0
    stopped=threading.Event(); monitor=None
    try:
        with FileLock(str(a.destination/'.download.lock'),timeout=0):
            records=[]
            for m in models:
                log('fetch_pinned_metadata',model=m['id'])
                try:
                    rec=metadata(m); rec['status']='metadata_verified'; records.append(rec)
                except Exception as exc:
                    report['models'].append({'id':m['id'],'status':'metadata_failed','error_type':type(exc).__name__})
                    raise
            report['models']=records
            if a.metadata_only:
                report['status']='metadata_only_no_weights_downloaded'
                return
            if not os.environ.get('TMUX') and not os.environ.get('SLURM_JOB_ID'):
                raise ValueError('long downloads require tmux or approved scheduler')
            remaining=sum(r['total_bytes'] for r in records if not (a.destination/r['id']/r['revision']/'VERIFIED.json').exists())
            report['storage']=storage_gate(a.destination,remaining,a.quota_attestation,a.allow_unknown_quota)
            log('storage_gate_passed',**report['storage'])
            log('storage_monitor',**storage_sample(a.destination))
            monitor=threading.Thread(target=monitor_storage,args=(a.destination,stopped),daemon=True); monitor.start()
            for rec in records:
                target=a.destination/rec['id']/rec['revision']
                rec['local_path']=str(target)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.exists():
                    old=json.loads((target/'VERIFIED.json').read_text())
                    if old['repo_id'] != rec['repo_id'] or old['revision'] != rec['revision']: raise ValueError('existing snapshot identity mismatch')
                    checked=verify(target,rec['files'])
                    if checked != old['files']: raise ValueError('previous verification manifest mismatch')
                    rec['status']='verified_existing'; continue
                staging=target.with_name(target.name+'.partial')
                log('snapshot_download',model=rec['id'],bytes=rec['total_bytes'])
                download_files(rec,staging)
                checked=verify(staging,rec['files'])
                receipt={'repo_id':rec['repo_id'],'revision':rec['revision'],'files':checked,'verified_at':datetime.now(timezone.utc).isoformat()}
                receipt_path=staging/'VERIFIED.json'
                if receipt_path.exists():
                    existing=json.loads(receipt_path.read_text())
                    if any(existing[k]!=receipt[k] for k in ('repo_id','revision','files')): raise ValueError('staging receipt mismatch')
                else: write(receipt_path,receipt)
                staging.rename(target)
                rec['status']='verified_downloaded'
            report['status']='verified_all'
    except Exception as exc:
        report['status']='blocked_or_failed'; report['error_type']=type(exc).__name__
        report['error_message']=re.sub(r'https?://\S+', '[URL REDACTED]', str(exc))
        report['traceback_frames']=[{'file':f.filename,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(exc.__traceback__)]
        # Do not include exception text or request URLs that could contain credentials.
        report['storage_error']=storage_error(exc)
        report['reason']=report['storage_error'] or (str(exc) if isinstance(exc,ValueError) else 'See stage and error type; partial files preserved for safe resume.')
        log('download_failed',error_type=type(exc).__name__,storage_error=report['storage_error'],error_message=report['error_message'],traceback_frames=report['traceback_frames']); exit_code=1
    finally:
        stopped.set()
        if monitor is not None: monitor.join(timeout=5)
        try: report['storage_final']=storage_sample(a.destination)
        except OSError: pass
        write(attempt,report); log('attempt_recorded',manifest=str(attempt),status=report['status'])
    if exit_code: sys.exit(exit_code)

if __name__=='__main__': main()
