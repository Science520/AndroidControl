set -euo pipefail
umask 077
B=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
A=$(realpath "$B/../../../..")
H=$(realpath "$A/../../..")
P=$(dirname "$A")/.bhe_transfer
QY=$A/experiments/remote_a100/qwen-env-20261114T075906Z/venv/bin/python
CY=$H/anaconda3/bin/python
export PYTHONPATH=$A/experiments/gui_factory/learning-20261117-v2/deps
export PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES='' HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
export BHE_RUN=${BHE_RUN:?provide a unique run ID}
D=$P/$BHE_RUN
O=$B/results/$BHE_RUN
cd "$B"
