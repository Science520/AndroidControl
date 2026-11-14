import importlib.util
from pathlib import Path
from datetime import datetime, timezone, timedelta
import hashlib
import json
import pytest

spec=importlib.util.spec_from_file_location('downloads',Path(__file__).resolve().parents[1]/'scripts/download_models.py')
d=importlib.util.module_from_spec(spec); spec.loader.exec_module(d)


def test_verified_file_hashes_and_no_path_escape(tmp_path):
    p=tmp_path/'weight.safetensors'; p.write_bytes(b'SYNTHETIC TEST BYTES')
    entry={'path':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'git_blob':None}
    assert d.verify(tmp_path,[entry])[0]['sha256']==entry['sha256']
    p.write_bytes(b'ALTERED TEST BYTES!!')
    with pytest.raises(ValueError): d.verify(tmp_path,[entry])
    with pytest.raises(ValueError,match='escapes'): d.safe_file(tmp_path,'../outside')
    with pytest.raises(ValueError,match='escapes'): d.safe_file(tmp_path,'/etc/passwd')


def test_small_files_bound_to_git_blob(tmp_path):
    p=tmp_path/'config.json'; p.write_text('{}')
    blob=hashlib.sha1(b'blob 2\0{}').hexdigest()
    entry={'path':p.name,'bytes':2,'sha256':None,'git_blob':blob}
    assert d.verify(tmp_path,[entry])[0]['sha256']==hashlib.sha256(b'{}').hexdigest()
    p.write_text('[]')
    with pytest.raises(ValueError,match='Git blob'): d.verify(tmp_path,[entry])


def test_quota_must_be_confirmed_current_and_sufficient(tmp_path):
    with pytest.raises(ValueError,match='quota_unconfirmed'): d.storage_gate(tmp_path,100,None)
    q={'confirmed_by':'user','evidence':'SYNTHETIC TEST ONLY','observed_at':datetime.now(timezone.utc).isoformat(),
       'destination':str(tmp_path),'available_bytes':20*1024**3}
    f=tmp_path/'quota.json';f.write_text(json.dumps(q))
    assert d.storage_gate(tmp_path,100,f)['required_bytes_with_reserve']>100
    q['available_bytes']=1;f.write_text(json.dumps(q))
    with pytest.raises(ValueError,match='insufficient'): d.storage_gate(tmp_path,100,f)
    q['available_bytes']=20*1024**3
    q['observed_at']=(datetime.now(timezone.utc)-timedelta(days=2)).isoformat();f.write_text(json.dumps(q))
    with pytest.raises(ValueError,match='one day'): d.storage_gate(tmp_path,100,f)


def test_unpinned_revision_refused_before_network():
    with pytest.raises(ValueError,match='immutable commit'): d.metadata({'repo_id':'test/test','revision':'main'})


def test_explicit_unknown_quota_gate_checks_filesystem(tmp_path, monkeypatch):
    from collections import namedtuple
    Usage=namedtuple('Usage','total used free')
    monkeypatch.setattr(d.shutil,'disk_usage',lambda _:Usage(30*1024**3,0,30*1024**3))
    result=d.storage_gate(tmp_path,100,None,allow_unknown_quota=True)
    assert result['quota']=='unknown' and result['write_probe']=='passed'
    assert not list(tmp_path.glob('.write-probe-*'))
    monkeypatch.setattr(d.shutil,'disk_usage',lambda _:Usage(1000,999,1))
    with pytest.raises(ValueError,match='insufficient filesystem'):
        d.storage_gate(tmp_path,100,None,allow_unknown_quota=True)


def test_unknown_quota_gate_refuses_exhausted_inodes(tmp_path,monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(d.shutil,'disk_usage',lambda _:SimpleNamespace(free=30*1024**3))
    monkeypatch.setattr(d.os,'statvfs',lambda _:SimpleNamespace(f_favail=0))
    with pytest.raises(ValueError,match='no available inodes'):
        d.storage_gate(tmp_path,0,None,allow_unknown_quota=True)


def test_wrapped_storage_errors_are_recognized_without_urls():
    import errno
    underlying=OSError(errno.EDQUOT,'Disk quota exceeded')
    wrapped=RuntimeError('redacted request failure'); wrapped.__cause__=underlying
    assert d.storage_error(wrapped)=='disk quota exceeded'
    assert d.storage_error(OSError(errno.ENOSPC,'No space left on device'))=='No space left on device'
    assert d.storage_error(RuntimeError('remote: quota exceeded'))=='disk quota exceeded'
    assert d.storage_error(RuntimeError('network timeout')) is None


def test_serial_download_stops_on_storage_error_preserving_partial(tmp_path,monkeypatch):
    import errno
    calls=[]
    def fake_download(**kwargs):
        assert kwargs['headers']=={'Accept-Encoding':'identity'}
        calls.append(kwargs['filename'])
        (tmp_path/'chunk.incomplete').write_bytes(b'preserved-partial')
        raise OSError(errno.EDQUOT,'Disk quota exceeded')
    monkeypatch.setattr(d,'hf_hub_download',fake_download)
    rec={'id':'test','repo_id':'test/test','revision':'a'*40,
         'files':[{'path':'one.safetensors','bytes':100},{'path':'two.safetensors','bytes':100}]}
    with pytest.raises(OSError): d.download_files(rec,tmp_path)
    assert calls==['one.safetensors']
    assert (tmp_path/'chunk.incomplete').read_bytes()==b'preserved-partial'
