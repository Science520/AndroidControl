# Runtime and verification · 30 December 2026 UTC

The bounded study consumed **0.14529 GPU-hours** from handoff intent through verified holder return, including the smoke test. Production accounted for 0.13358 GPU-hours and smoke for 0.01170. The corresponding sum through worker exit was 0.13972 GPU-hours. Time sums across assigned devices. No additional allocation or training was used.

| Stage | GPU | Replies | Batches | Worker interval (s) | Through return (s) | Generation (s) | Peak allocated (GiB) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Smoke | 0 | 32 | 4 | 37.99 | 42.14 | 16.28 | 8.83 |
| Production | 0 | 656 | 96 | 232.29 | 239.95 | 211.72 | 8.92 |
| Production | 1 | 656 | 96 | 232.71 | 240.95 | 212.68 | 8.92 |

Production sustained 3.09 replies per GPU-second of synchronized generation, 3.03 across the batch spans and 2.82 including startup through worker exit. The two concurrent cards completed 1,312 replies in about 241 seconds through return, approximately 5.45 replies per wall second. The batch size was eight with one final singleton in each seed, arm and format. The same case was last in every sweep. All seed pairs used one device each. Each worker loaded the pinned base once, cached the pixel arrays and verified the S/Z/S switch and all subsequent adapter loads against 144 tensors apiece. No development flags were raised and no seeds were removed.

## GPU use and return

The existing controller checked the two live single-holder A100 assignments, suspended the matching process during its handoff, and resumed that same process. Its independent watchdog remained in place. No process was killed. Only GPUs 0 and 1 were used.

* GPU 0 returned from smoke at 16:07:01 UTC. Production began after the technical seal. The original holders on GPUs 0 and 1 passed the production return checks at 16:11:05 and 16:11:06 UTC. All three receipts confirm matching identity and original contexts. The final two utilization readings for the production returns were 100%, 100% and 100%, 94% respectively. A separate live recheck confirmed both.
* Utilization was sampled approximately once per second. Across the two production batch spans 427 of 429 samples were nonzero, with means of 68.35% and 68.46%. Each GPU read zero once at 16:09:47 UTC during a slower batch. Both kept their memory allocations and recovered to 54% and 56% on the next sample. No sustained production stall occurred. Continuous nonzero utilization was not achieved.
* Including import, loading and cleanup, 17 of 460 production samples and 11 of 38 smoke samples read zero. Five of those smoke zeros fell within the cold first batch. The remaining smoke batches had no zero samples. No artificial GPU work was added.

## Audit trail

The first CPU PNG check failed because the verifier was called after EXIF access. Full image decoding resolved this before the design freeze. The label screen was tightened before output, as documented in [sources](../../sources.md). No inference attempt failed. Transformers warned that the inherited temperature is ignored for greedy decoding. The pinned repetition penalty remained 1.05. No generation settings changed.

The production seal was written at 16:11:09 UTC. A separate CPU process verified and scored every response, including the stop and cap checks, before analysis. A further independent pass decoded all production suffixes and reproduced the scores. It checked eight synthetic boundary cases, including duplicate keys, missing and surplus fields, caps, invalid coordinates and the inclusive 0.14 radius. Independent CPU calculations recovered every cell count, paired interval, Holm value and all 50,000 bootstrap estimates. The unmodified studies and manuscript remain separate.

[Detailed runtime](runtime.csv) · [Monitoring hashes](runtime.json) · [Smoke receipt](smoke.json) · [Production receipts](production.json) · [Environment](environment.json) · [Analysis versions](analysis.json)
