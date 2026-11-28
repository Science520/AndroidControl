"""After extraction: every eligible screenshot present, none from a sealed episode, images readable, sizes versus the device record. Writes audit/extraction_audit.json."""
import collections, hashlib, json, os, pathlib
from PIL import Image
D = pathlib.Path(__file__).resolve().parents[1]; S = D / 'screenshots'; sealed = set(json.loads((D / 'sealed_episode_ids.json').read_text())); R = [json.loads(l) for l in open(D / 'common/records_eligible.jsonl')]
have = set(os.listdir(S)); want = {r['screenshot_file'] for r in R}; missing = sorted(want - have); extra = sorted(have - want); sealed_files = [f for f in have if f.rsplit('_', 1)[0] in sealed]
sizes = collections.Counter(); mism = 0; bad = 0; bytes_total = 0; sample = sorted(R, key=lambda r: hashlib.sha256(r['source_id'].encode()).hexdigest())[:3000]
for r in sample:
    p = S / r['screenshot_file']
    if not p.exists(): continue
    try:
        with Image.open(p) as im: w, h = im.size; im.verify()
    except Exception: bad += 1; continue
    sizes[f"{r['device_name']}: {w}x{h} (record {r['device_w']}x{r['device_h']})"] += 1; mism += (w, h) != (r['device_w'], r['device_h'])
for f in have: bytes_total += (S / f).stat().st_size
out = {'eligible_screenshots_expected': len(want), 'present': len(want & have), 'missing': len(missing), 'missing_examples': missing[:5], 'unexpected_files': len(extra), 'files_from_sealed_episodes': len(sealed_files), 'extracted_bytes': bytes_total,
       'images_opened_and_verified': len(sample) - bad, 'unreadable_in_sample': bad, 'size_differs_from_device_record_in_sample': mism, 'sizes_in_sample': dict(sizes.most_common(12))}
(D / 'audit/extraction_audit.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out))
