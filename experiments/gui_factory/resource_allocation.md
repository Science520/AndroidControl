# Resource allocation and budgets

Use only UUIDs in registry/allocation.json. One factory GPU job at a time is enforced by a global advisory lock plus per-UUID lock. Before launch, require <=256 MiB used memory and <=10% GPU utilization. External schedulers do not honor these locks; allocation beyond the visible project devices must be coordinated separately. No existing workload is preempted. CPU workers sleep when no useful job is ready.

| Job | Budget before execution | Observed |
|---|---|---|
| Source acquisition |128 MiB payload; no large downloads without personal quota |16,171,395 bytes + separately accounted metadata |
| Representations |1 A100,16 GiB estimate,10 min estimate,30 min timeout, batch4 |41 screenshots/41 instructions/92 regions/35 transitions; ~7.17 GiB peak allocated, ~7.66 GiB reserved;24.66 s from model construction through features, about92 s worker wall time including imports/hash verification |
| Teacher |1 A100,20 GiB estimate,10 min estimate,30 min timeout, batch2,max128 output tokens |8 retained candidates;13.60 s successful model/decoding stage; attempt1 failed, attempt2 succeeded; see per-batch peaks/logs |
| Relation mining |CPU,10 min timeout,<=128 input examples |41 nodes/406 edges;0.48 s mining stage, excluding interpreter/import startup |
| Training |dataset/split validation first |not launched; no eligible official training/validation pool |

GPU history: logs/gpu_utilization.jsonl (30-second polling, rotated at10 MiB). Brief jobs may fall between samples; per-job torch peak-memory measurements supplement this history. Worker locks are released at job exit. All four visible GPUs were idle again after the pilot. A free GPU need not be filled.

Existing real jobs were left alone. The artificial utilization process was stopped and will not be relaunched. Fifth GPU and personal quota remain unverified.

