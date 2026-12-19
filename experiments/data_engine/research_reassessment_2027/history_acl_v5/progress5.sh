set -eu
cd "$(dirname "$0")"
X=$PWD/private
cd ../../../..
date -u
tail -4 "$X/flow.log"
for f in "$X"/dev.log "$X"/cycle.log;do if [ -e "$f" ];then tail -3 "$f" | cut -c1-145;fi;done
phase=$(python -c "import json;print(json.load(open('$X/status.json'))['phase'])")
if test -s "$X/$phase/lease"; then
 for f in "$(cat "$X/$phase/lease")"/jobs/*.log;do if test -s "$f";then echo "$(basename "$f") $(tail -1 "$f"|cut -c1-135)";fi;done
fi
nvidia-smi --query-gpu=index,utilization.gpu,memory.used --format=csv
