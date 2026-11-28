"""Copy ELIGIBLE annotation files out of a git clone of the dataset repo, verifying each against the git blob hash published by the
official Hub API, then remove the clone's annotation directory so that no sealed annotation stays on disk."""
import hashlib, json, os, pathlib, shutil, sys
D = pathlib.Path(__file__).resolve().parents[1]; C = D / 'raw/_repo_clone'; REV = '61632d0f3f4d51d7e9561ce4f84347dd06b2019d'
exp = {x['path'].split('/')[-1][:-5]: (x['oid'], x['size']) for x in json.loads((D / 'raw/upstream/tree_annotations.json').read_text()) if x['type'] == 'file'}
elig = json.loads((D / 'eligible_episode_ids.json').read_text()); blob = lambda b: hashlib.sha1(b'blob %d\0' % len(b) + b).hexdigest(); head = os.popen(f'git -C {C} rev-parse HEAD').read().strip()
ok, bad = {}, []
for e in elig:
    dst = D / 'raw/annotations' / f'{e}.json'; src = C / 'annotations' / f'{e}.json'
    b = dst.read_bytes() if dst.exists() else (src.read_bytes() if src.exists() else b'')
    if blob(b) == exp[e][0]:
        if not dst.exists(): dst.write_bytes(b)
        ok[e] = {'git_blob_sha1': exp[e][0], 'bytes': exp[e][1]}
    else: bad.append(e)
(D / 'raw/annotations_manifest.json').write_text(json.dumps({'revision': REV, 'clone_head': head, 'verified': len(ok), 'failed': bad, 'files': ok}))
n_clone = len(list((C / 'annotations').glob('*.json'))) if (C / 'annotations').exists() else 0
if not bad and head == REV:
    shutil.rmtree(C / 'annotations', ignore_errors=True); shutil.rmtree(C / '.git', ignore_errors=True)  # sealed annotations are not kept
print(json.dumps({'clone_head_matches_revision': head == REV, 'annotation_files_in_clone': n_clone, 'eligible_verified': len(ok), 'failed': len(bad), 'sealed_annotations_left_on_disk': len(list((C / 'annotations').glob('*.json'))) if (C / 'annotations').exists() else 0,
                  'files_in_raw_annotations': len(list((D / 'raw/annotations').glob('*.json')))})); sys.exit(1 if bad or head != REV else 0)
