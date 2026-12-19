set -euo pipefail
umask 077
cd "$(dirname "$0")"
for m in q g t; do
  ( until [ -s "private/$m/bound.json" ]; do sleep 20; done
    case "$m" in
      g) until test -f private/net/gemma/model-00002-of-00002.safetensors && test -f private/net/gemma/model-00001-of-00002.safetensors;do sleep 15;done ;;
      t) until test -f private/net/tars/model-00007-of-00007.safetensors;do sleep 15;done ;;
    esac
    python -Bu family.py "$m" > private/proof"$m".log 2>&1
  ) &
done
wait
