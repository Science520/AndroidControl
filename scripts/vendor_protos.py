"""Fetch only official protobuf definitions; run once to regenerate committed bindings."""
import json
import pathlib
import subprocess
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'src/androidcontrol_annotation/_vendor'
PROTOS = ROOT / 'vendor/protos'
def fetch(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()
commit = json.loads(fetch('https://api.github.com/repos/google-deepmind/android_env/commits/main'))['sha']
files = json.loads(fetch('https://api.github.com/repos/google-deepmind/android_env/contents/android_env/proto/a11y?ref=' + commit))
for item in files:
    if item['name'].endswith('.proto'):
        p = PROTOS / 'android_env/proto/a11y' / item['name']
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(fetch(item['download_url']))
for name in ['example.proto', 'feature.proto']:
    p = PROTOS / 'tensorflow/core/example' / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(fetch('https://raw.githubusercontent.com/tensorflow/tensorflow/v2.20.0/tensorflow/core/example/' + name))
OUT.mkdir(parents=True, exist_ok=True)
subprocess.run([str(ROOT / '.venv/bin/python'), '-m', 'grpc_tools.protoc', '-I' + str(PROTOS), '--python_out=' + str(OUT), *map(str, PROTOS.rglob('*.proto'))], check=True)
for p in OUT.rglob('*_pb2.py'):
    s = p.read_text().replace('from android_env.', 'from androidcontrol_annotation._vendor.android_env.').replace('from tensorflow.', 'from androidcontrol_annotation._vendor.tensorflow.')
    p.write_text('# Local change: official proto bindings generated here; Python imports rewritten to a private namespace.\n' + s)
    for parent in [p.parent, *p.parents]:
        if not parent.is_relative_to(OUT): break
        (parent / '__init__.py').touch()
(ROOT / 'vendor/proto_versions.json').write_text(json.dumps({'android_env_commit': commit, 'tensorflow_tag': 'v2.20.0'}, indent=2) + '\n')
print(commit)
