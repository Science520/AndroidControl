"""Matched masked-input LoRA run on GUIOdyssey: lora/train_masked.py's main() with the GUIOdyssey prompt, action set and data
directory (see go_common.py). Same model revision, LoRA, optimizer, schedule, pixel limits, exposure budget and decoding."""
import hashlib, json, pathlib, sys
import go_common
T = go_common.patch()
if __name__ == '__main__':
    T.main(); out = pathlib.Path(sys.argv[sys.argv.index('--out') + 1]); sha = lambda p: hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
    (out / 'wrapper.json').write_text(json.dumps({'dataset': 'gui_odyssey', 'wrapper_sha256': sha(__file__), 'go_common_sha256': sha(go_common.__file__), 'system_prompt_sha256': hashlib.sha256(go_common.SYSTEM.encode()).hexdigest(), 'action_types': go_common.TYPES}, indent=1))
