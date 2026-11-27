#!/usr/bin/env bash
# Full A->B->C->D run.  Usage:
#   GPUS=0,1,2,3 bash run_pipeline.sh OUT_DIR records1.jsonl [records2.jsonl ...]
# Stage A fans out one process per GPU (resumable: rerun the same command after a crash).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
PY="${PY:-$ROOT/experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python}"
mkdir -p "$1"; OUT="$(realpath "$1")"; shift; RECS=(); for f in "$@"; do RECS+=("$(realpath "$f")"); done
IFS=',' read -ra G <<< "${GPUS:-0,1,2,3}"
W=${#G[@]}
export PYTHONPATH="$HERE" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=8 TOKENIZERS_PARALLELISM=false
mkdir -p "$OUT/logs"
cd "$ROOT"

echo "== A: representations on $W GPUs"
pids=()
for r in "${!G[@]}"; do
  CUDA_VISIBLE_DEVICES=${G[$r]} "$PY" -m engine.a_represent --records "${RECS[@]}" --out "$OUT/A" \
    --rank "$r" --world "$W" ${A_ARGS:-} > "$OUT/logs/A.rank$r.log" 2>&1 &
  pids+=($!)
done
for p in "${pids[@]}"; do wait "$p"; done
"$PY" -m engine.a_represent --records "${RECS[@]}" --out "$OUT/A" --merge

export CUDA_VISIBLE_DEVICES=${G[0]}
echo "== B: alignment";  "$PY" -m engine.b_align   --records "${RECS[@]}" --features "$OUT/A" --out "$OUT/B" ${B_ARGS:-}
echo "== C: mining";     "$PY" -m engine.c_mine    --records "${RECS[@]}" --features "$OUT/A" --align "$OUT/B" --out "$OUT/C" ${C_ARGS:-}
echo "== D: utility";    "$PY" -m engine.d_utility --records "${RECS[@]}" --features "$OUT/A" --align "$OUT/B" --mine "$OUT/C" --out "$OUT/D" ${D_ARGS:-}
echo "done -> $OUT/{A,B,C,D}/summary.json"
