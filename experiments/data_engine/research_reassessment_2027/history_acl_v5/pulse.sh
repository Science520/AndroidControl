#!/bin/bash
set -eu
cd "$(dirname "$0")"
date -u
tail -2 private/flow.log |cut -c1-132
tail -2 private/cycle.log |cut -c1-132
tail -1 private/tars.range.log |cut -c1-82
tail -2 private/device.log |cut -c1-122
for f in private/{boot3,device,tars,gemma}.exit;do if test -f "$f";then echo "$f $(cat "$f")"; fi;done
X=$PWD/private
cd ../../../..
python - "$X" <<'PY'
import sys,json,time
from pathlib import Path
p=Path(sys.argv[1])
s=json.loads((p/'status.json').read_text())
print(s['state'],s['phase'],round(time.time()-s['heartbeat_unix']),'s',s['holders_ok'],s['training_exposures'],s['charged_sequences'],round(s['gpu_hours'],2))
l=p/s['phase']/'lease'
if l.is_file():
 for f in sorted((Path(l.read_text().strip())/'jobs').glob('*.log')):
  with f.open('rb') as fp:
   fp.seek(max(0,f.stat().st_size-240))
   print(f.name,(fp.read().decode(errors='replace').splitlines()or [''])[ -1][:105])
PY
nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv,noheader
