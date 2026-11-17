import json,os,pathlib,sys,time
from lease import identity,alive
d=pathlib.Path(sys.argv[1]);m=json.loads((d/"lease.json").read_text())
while not (d/"child.json").exists():
    if not alive(m["owner"]):sys.exit(125)
    time.sleep(.05)
assert json.loads((d/"child.json").read_text())==identity(os.getpid())
if not alive(m["owner"]):sys.exit(125)
os.execvp(sys.argv[2],sys.argv[2:])
