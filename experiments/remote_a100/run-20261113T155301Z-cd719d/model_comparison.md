# Model comparison — no inference executed

| Model | Pinned revision | Files (GB, metadata) | Download | Inference | Metrics |
|---|---|---:|---|---|---|
| Qwen/Qwen2.5-VL-3B-Instruct | `66285546d2b821cf421d4f5eb2576359d3770cd3` | 7.521 | Not started: quota unconfirmed | Not executed | N/A |
| Qwen/Qwen2.5-VL-7B-Instruct | `cc594898137f460bfe9f0759e9844b3ce807cfb5` | 16.596 | Not started: quota unconfirmed | Not executed | N/A |
| HuggingFaceTB/SmolVLM2-2.2B-Instruct | `be92141c8d0ceb98596a923c308ac2bbb4a7c466` | 8.992 | Not started: quota unconfirmed | Not executed | N/A |
| ByteDance-Seed/UI-TARS-1.5-7B | `683d002dd99d8f95104d31e70391a39348857f4e` | 33.185 | Not started: quota unconfirmed | Not executed | N/A |

All four public repositories were reachable and ungated at these pinned revisions. Public metadata is not a downloaded-model checksum verification.

Native model interfaces remain unvalidated on this server. The legacy `uitars_1000` parser has synthetic tests, but this does not establish native UI-TARS-1.5 coordinate units. The [official coordinate guide](https://github.com/bytedance/UI-TARS/blob/main/README_coordinates.md) describes resized-image pixel coordinates. A dedicated native prompt/processor/coordinate smoke test is required; the generic JSON condition must not be silently used. No prompt selection or test-set inference occurred.

Qwen 3B uses the [pinned research license](https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct/blob/66285546d2b821cf421d4f5eb2576359d3770cd3/LICENSE); the other pinned cards identify Apache 2.0.
