#!/usr/bin/env bash
# Resumable parallel download of the public AndroidControl release (gs://gresearch/android_control).
# Holds an exclusive lock: a second invocation exits immediately instead of writing the same files.
cd "$(dirname "$0")"
exec 9>.download.lock
flock -n 9 || { echo "download already running"; exit 0; }
B=https://storage.googleapis.com/gresearch/android_control
for f in splits.json test_subsplits.json; do [ -s $f ] || curl -sfL -o $f $B/$f; done
seq -f "%05g" 0 19 | xargs -P 10 -I{} sh -c \
  'f=android_control-{}-of-00020; for t in 1 2 3 4 5 6 7 8 9 10; do curl -sfL --retry 5 -C - -o $f '"$B"'/$f && { echo done $f; exit 0; }; sleep 15; done; echo FAILED $f'
