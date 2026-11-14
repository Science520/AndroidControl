"""Public browser origin must never change the internal listener or data paths."""
from types import SimpleNamespace
import pytest
import requests
from androidcontrol_annotation import service

@pytest.mark.parametrize('public,expected',[(None,'http://127.0.0.1:8080'),('http://127.0.0.1:8081','http://127.0.0.1:8081')])
def test_browser_host_and_listener_are_independent(tmp_path,monkeypatch,public,expected):
    cfg=SimpleNamespace(url='http://127.0.0.1:8080',state_root=tmp_path/'state',media=tmp_path/'media')
    monkeypatch.setattr(service,'credentials',lambda cfg:{'username':'synthetic','password':'synthetic','api_key':'synthetic'})
    def no_server(*a,**kw):raise requests.ConnectionError('synthetic offline fixture')
    monkeypatch.setattr(service.requests,'get',no_server)
    if public is None:monkeypatch.delenv('LABEL_STUDIO_HOST',raising=False)
    else:monkeypatch.setenv('LABEL_STUDIO_HOST',public)
    captured={}
    class CapturedExec(Exception):pass
    def execve(exe,args,env):
        captured.update(exe=exe,args=args,env=env)
        raise CapturedExec()
    monkeypatch.setattr(service.os,'execve',execve)
    with pytest.raises(CapturedExec):service.start(cfg,detach=False)
    assert captured['env']['LABEL_STUDIO_HOST']==expected
    assert captured['args'][1:]==['start','--no-browser','--internal-host','127.0.0.1','--port','8080','--enable-legacy-api-token','--log-level','WARNING']
    assert captured['env']['LABEL_STUDIO_DATABASE_NAME']==str(cfg.state_root/'label-studio/label_studio.sqlite3')
    assert captured['env']['LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT']==str(cfg.media)
