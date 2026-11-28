#!/bin/bash
# Extract ONLY the screenshots of eligible episodes from the split archive (sealed screenshots stay inside the archive).
cd "$(dirname "$0")/.." || exit 1
python3 -c "
import json
for l in open('common/records_eligible.jsonl'): print('screenshots/'+json.loads(l)['screenshot_file'])" > audit/eligible_screenshot_list.txt
mkdir -p _extract && cd _extract && ../tools/root/usr/lib/p7zip/7z l ../raw/screenshots/screenshots.zip > ../logs/7z_list.log 2>&1
head -30 ../logs/7z_list.log | tail -12; grep -c "\.png" ../logs/7z_list.log
