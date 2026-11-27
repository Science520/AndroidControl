#!/usr/bin/env bash
# Download -> convert -> filter (train+validation only; test never loaded) -> A..D on all GPUs.
# Safe to rerun: every step resumes. Run inside tmux:  tmux new -s gui_engine 'bash orchestrate_androidcontrol.sh'
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$HERE/../.." && pwd)"; cd "$ROOT"
RAW=$HERE/raw/android_control; CONV=$HERE/data/android_control; RUN=$HERE/runs/androidcontrol_v1
REVIEW_PY=$ROOT/experiments/remote_a100/runtime/review-env/bin/python

# 1. wait for the download (started separately by raw/android_control/download.sh) while converting finished shards
nohup bash "$RAW/download.sh" >> "$RAW/download.log" 2>&1 &  # no-op if already running (flock)
while :; do
  PYTHONPATH=$ROOT/src "$REVIEW_PY" "$HERE/adapters/androidcontrol.py" --raw "$RAW" --out "$CONV" --jobs 20 | grep -v "^skip" || true
  n=$(find "$CONV" -maxdepth 1 -name 'android_control-*.jsonl' 2>/dev/null | wc -l)
  echo "[$(date +%T)] converted $n/20 shards; raw $(du -sh "$RAW" | cut -f1)"
  [ "$n" -ge 20 ] && break
  sleep 300
done

# 2. filter: train + validation (test and reserved_pilot excluded before any model sees them)
mkdir -p "$RUN"
python3 - "$CONV" "$RUN/records.jsonl" <<'EOF'
import sys, json, glob, collections
c = collections.Counter()
with open(sys.argv[2], "w") as out:
    for f in sorted(glob.glob(sys.argv[1] + "/android_control-*.jsonl")):
        for line in open(f):
            s = json.loads(line)["split"]; c[s] += 1
            if s in ("train", "validation"): out.write(line)
print("split counts:", dict(c))
EOF

# 3. engine
GPUS=${GPUS:-0,1,2,3} A_ARGS="--batch 48 --chunk 4096" bash "$HERE/run_pipeline.sh" "$RUN" "$RUN/records.jsonl"
