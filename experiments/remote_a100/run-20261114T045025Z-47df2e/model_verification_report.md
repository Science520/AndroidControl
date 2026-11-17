# Pinned metadata verified; weights not downloaded

The existing downloader ran with `--metadata-only` in ac_download. It verified each exact upstream commit and obtained file sizes plus upstream LFS SHA256 / Git blob IDs. No safetensors, processor assets or tokenizer files were downloaded. Upstream expected hashes are in model_download_manifest.json; they are not local weight-verification results.

| Model | Pinned revision | Selected bytes | Status |
|---|---|---:|---|
| qwen25_vl_3b | `66285546d2b821cf421d4f5eb2576359d3770cd3` | 7,520,918,095 | metadata verified; weights absent |
| qwen25_vl_7b | `cc594898137f460bfe9f0759e9844b3ce807cfb5` | 16,595,979,762 | metadata verified; weights absent |
| smolvlm2_2p2b | `be92141c8d0ceb98596a923c308ac2bbb4a7c466` | 8,992,153,965 | metadata verified; weights absent |
| uitars15_7b | `683d002dd99d8f95104d31e70391a39348857f4e` | 33,184,695,056 | metadata verified; weights absent |

Selected total 66,293,746,878 bytes; all four require 77,031,165,118 remaining bytes including 10 GiB reserve. Local per-file SHA256 verification, native model-loading smoke tests and inference are pending the storage gate. No verified snapshot was overwritten. The exact metadata attempt and log remain under model_metadata/ and logs/model_metadata.log.

After verified quota evidence, use a new timestamped download attempt with the existing downloader and a one-model YAML retaining the exact pinned revision. Download Qwen 3B first; verify every file, then pass its native model-loading smoke test before starting the next model. Do not launch the all-model transfer before this sequential smoke-test gate.
