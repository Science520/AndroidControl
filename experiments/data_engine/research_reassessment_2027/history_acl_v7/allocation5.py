"""Bound to the same Kubernetes job, device allowlist and system clock."""
from protocol3 import *
import socket
def allocation():
    c=Path('/proc/self/cgroup').read_text()
    assert 'kubepods' in c
    nav=subprocess.check_output(['nvidia-smi','--query-gpu=index,uuid,name,memory.total','--format=csv,noheader,nounits'],text=True)
    g=[x.split(', ') for x in nav.strip().splitlines()]
    reg=read(D0/'private/current.json')['gpus']
    assert len(g)==len(reg)==4 and all(int(i)==j and u==reg[j]['uuid'] and 'A100' in a and int(m)>80000 for j,(i,u,a,m) in enumerate(g))
    return dict(host=sha(socket.gethostname()),group=sha(c),device_set=sha(nav),devices=len(g),registration=digest(D0/'private/current.json'))
