# Dataset inventory and acquisition assessment

[Pre-download ranked plan](datasets/acquisition_plan.md). Official source cards and remote file metadata are preserved under datasets/discovery at pinned commits. Counts below are inventory observations or publisher claims, not measured model results. Remote stored bytes can include duplicate formats/components and differ from expanded disk usage.

| Publisher dataset | Pinned revision | Remote stored bytes | Declared card license |
|---|---|---|---|
| Yuxiang007/AMEX | `17196b29c88dd48a7fb90ef9131bc5c7bf39f26e` | 93,606,581,850 | cc-by-4.0 |
| mllmTeam/MobileViews | `c734715eb90a8f3ac0c80973f93ee63950e5a8c8` | 475,471,584,279 | mit |
| alibabagroup/CMGUI | `bd62dc5652ba565341a8217398aa251cc5aca6d5` | 175,267,654,043 | cc-by-4.0 |
| lgy0404/MemGUI-3K | `003822b5aa3d5450232b8e6305d3094f564a1cf1` | 48,714,083,624 | apache-2.0 |
| UI-MOPD/Uni-GUI-OpenMobile | `774eb20f97724bf64faa9e66b1572f05b1688e38` | 9,384,688,170 | apache-2.0 |

| Source | Structure, supervision and images | Hierarchy and splits | Evaluation/overlap concerns |
|---|---|---|---|
| [AndroidControl](https://github.com/google-research/google-research/tree/master/android_control) / [paper](https://arxiv.org/abs/2406.03679) |GZIP TFRecord episodes, PNG observations, episode goal and per-action step instructions, raw JSON actions |Serialized accessibility forests; official train/validation/test and test subsplits |Step instructions can repeat across multiple actions; exclude whole existing pilot/dev episodes. README Apache-2.0; paper datasheet also mentions noncommercial use: preserve both and resolve before redistribution. |
| [AITW](https://github.com/google-research/google-research/tree/master/android_in_the_wild) / [paper](https://arxiv.org/abs/2307.10088) |GZIP TFRecord steps, encoded screens of varying resolution; goal, touch/lift gestures, typing/buttons/status |OCR/UI boxes are not accessibility trees; official episode and four OOD splits |Official action-matching metric; Single derives from multistep data, so cross-component leakage risk. Exact downloadable bytes and data-specific license not independently resolved here; not acquired. |
| [AMEX](https://huggingface.co/datasets/Yuxiang007/AMEX) / [paper](https://arxiv.org/abs/2407.17490) |PNG+JSON elements and instruction-action chains; TAP/SWIPE/status preserved, full images in multipart ZIP |Element boxes/descriptions available; no complete raw tree in sample; sample official split unspecified |Publisher reports ScreenSpot/AndroidControl experiments. Shared apps/screens and secondary controls require auditing. Only5-step publisher sample acquired, not94 GB full release. |
| [CMGUI](https://huggingface.co/datasets/alibabagroup/CMGUI) / [paper](https://arxiv.org/abs/2603.08533) |Episode JSONL, variable-resolution PNG, Chinese instructions, pixel touch/lift coordinates and boxes |Explicit train/test files; hierarchy not declared in card |CMGUI-Bench386 episodes/2547 steps; test may allow multiple boxes. Recommended next full source for relational research, but175 GB stored release requires verified quota. |
| [MobileViews](https://huggingface.co/datasets/mllmTeam/MobileViews) / [paper](https://arxiv.org/abs/2409.14337) |Screenshot/view-hierarchy and trace collections; mixed archive components; do not assume every screen has a task instruction/action |View hierarchies; exact per-component split/transition conventions still need archive inspection |Research value for layouts; Android/Rico-like screens and repeated navigation states need duplicate checks. MIT card declaration retained; no acquisition. |
| [Uni-GUI-OpenMobile](https://huggingface.co/datasets/UI-MOPD/Uni-GUI-OpenMobile) / [paper](https://arxiv.org/abs/2607.04425) |Per-episode task.json and PNG; source plan uses0–1000 coordinates; teacher rollout provenance |No raw tree in imported episodes; split1 naming is not treated as train/test declaration |AndroidWorld task overlap; machine rollouts are never human approvals. Four distinct source apps imported,36 supplied steps. One source step-number gap retained. |
| [MemGUI-3K](https://huggingface.co/datasets/lgy0404/MemGUI-3K) / [paper](https://arxiv.org/abs/2606.19926) |Trajectory JSONL plus PNG multipart archives; memory operations and assistant/user records |Explicit train/test trajectories and split index; hierarchy availability unresolved |Long-horizon memory benchmark; source memory/reasonableness labels have their own authority. Audit task/image overlap before mixing; no acquisition. |

## Exact local AndroidControl coverage

Original source object: android_control/android_control-00015-of-00020. Local import is a sequential prefix with40 complete decoded episode records,261 observations; no full shard verified.19 other shards are entirely uncollected, and the remainder of shard15 is uncollected. Full discovered source objects total49,930,448,595 bytes (about49.93 GB).

Available episode IDs: 15, 35, 55, 75, 95, 115, 135, 155, 195, 215, 255, 276, 296, 316, 336, 356, 396, 416, 437, 457, 477, 517, 537, 557, 617, 697, 717, 738, 758, 778, 798, 818, 858, 898, 938, 958, 978, 998, 1018, 1058.

Official local composition:35 train episodes,5 test,0 validation. All35 train episodes belong to prior pilot/development reservations and remain excluded. The5 nonreserved test episodes produce33 observations; these remain test, never pilot extraction/training data. Official split files contain13,603 train,137 validation and1,543 test episodes. Missing episode IDs by split are explicitly recorded in inventory/uncollected_episode_ids.json; available shard/record hashes, partial prefix sizes and upstream object generations are in inventory/androidcontrol.json. Existing TensorFlow Example/protobuf importer is reused through its verified canonical outputs; no TensorFlow reinstall or reinterpretation of action semantics.

## Current imported sample

74 common-schema records:33 untouched official-test AndroidControl references,5 unassigned AMEX steps and36 unassigned Uni-GUI steps. Only the41 unassigned sample steps enter extraction/mining; source splits remain unassigned pending a prospective training/validation design.228 reserved AndroidControl observations are excluded entirely from the new pool. No instruction string is merged based on similarity. No current source sample is called human-approved by this project.

