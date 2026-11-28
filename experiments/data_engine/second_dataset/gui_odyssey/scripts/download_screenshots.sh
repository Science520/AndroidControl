#!/bin/bash
# Resumable download of the nine screenshot archive parts from the mirror, three at a time; sha256 checked against the official Hub LFS ids.
cd "$(dirname "$0")/.." || exit 1
REV=61632d0f3f4d51d7e9561ce4f84347dd06b2019d; M=https://hf-mirror.com/datasets/hflqf88888/GUIOdyssey/resolve/$REV/screenshots
python3 -c "
import json;[print(x['path'].split('/')[-1], x['lfs']['oid'], x['lfs']['size']) for x in json.load(open('raw/upstream/tree_screenshots.json'))]" > raw/upstream/screenshots_expected.txt
fetch() { f=$1; for try in 1 2 3 4 5 6 7 8; do wget -c --no-proxy -nv --tries=5 --timeout=60 -U curl -O raw/screenshots/$f "$M/$f" >> logs/wget_$f.log 2>&1 && break; sleep 20; done; echo "$(date -u +%FT%TZ) fetched $f rc=$?"; }
export -f fetch; export M
cut -d' ' -f1 raw/upstream/screenshots_expected.txt | xargs -P 6 -I{} bash -c 'fetch {}'
ok=1; : > raw/screenshots_manifest.txt
while read f oid size; do got=$(sha256sum raw/screenshots/$f | cut -d' ' -f1); sz=$(stat -c %s raw/screenshots/$f)
  if [ "$got" = "$oid" ] && [ "$sz" = "$size" ]; then echo "OK $f $oid $size" >> raw/screenshots_manifest.txt; else echo "MISMATCH $f got=$got size=$sz expected=$oid $size" >> raw/screenshots_manifest.txt; ok=0; fi; done < raw/upstream/screenshots_expected.txt
echo "$(date -u +%FT%TZ) SCREENSHOTS_DONE ok=$ok"
