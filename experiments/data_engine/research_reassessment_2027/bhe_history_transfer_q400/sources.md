# Sources and reconstruction decisions · 2026-12-30 UTC

Li et al., [On the Effects of Data Scale on UI Control Agents](https://www.proceedings.com/content/079/079017-2925open.pdf), Table 6 and Appendix C.3–4. The action vocabulary includes absolute coordinate clicks and long presses. The paper describes preprocessing such as combining a focus tap with typing and adding terminal episode status. Its history examples use indexed, human-readable commands with bracketed targets and associated outcomes. A statement about usual success cannot label an individual event. We retain v9's existing commands, normalizations, numbering, English prompt and answer schema. Only taps receive names in N. An outcome would occupy its own line. No resegmentation, new terminal token or text generation.

The [Mobile-Agent builder, lines 267–281](https://github.com/X-PLUG/MobileAgent/blob/89f32f36745ec3cb2d5b9ad85d617060d4343c41/Mobile-Agent-v3.5/android_world_v3.5/android_world/agents/mobile_agent_v3_agent.py#L267-L281) combines up to five actions with summaries and success or failure on the same line, including feedback for failures. Code A triggers success. We have no corresponding execution log. We retain at most three events and omit summaries and feedback. Source blob 4cc3d4a231786c05ad299d45c76a3c70f590997b. These are reconstructions, never live traces.

The [AndroidControl schema](https://github.com/google-research/google-research/blob/master/android_control/README.md) pairs each observation with an accessibility forest and places action j between observations j and j+1. README blob 4f5ec1ce4e0155cc12b22dc338e78324b9b86d3e. See coverage.json for SHA-256 hashes of both fetched files, the converted train inventory, recovery script and tree indices. No raw mixed-split records were needed. The existing [recovery audit](../stage5/accessibility_tree/acquisition_report.md) describes the allowlist and protobuf verification.

## Observation checks

* Match Q400 episode hashes in order. Use only j−3 through j−1 within the episode for decision j. Verify 813 prior commands against the original conversion including round(x/width,4) and round(y/height,4). Only the train source rows for these earlier steps enter reconstruction. Never use the later image, low-level instructions, current action, future actions or reference as a target or outcome source.
* Tap fields were exactly action_type, x and y. The source annotations and provenance have no execution outcome, and no agent log is paired with these demonstrations. No recorded target text in the command. Across 470 historical taps, zero have verifiable outcomes. Episode continuation, workflow completion and the old synthetic Q7 field supply no evidence.
* Match historical PNG SHA-256, decoded dimensions and unchanged orientation. Use native top-left coordinates, x right, y down, half-open screen rectangles. Check episode, ordinal pre-tap step, PNG hash and tree payload SHA-256 against the recovery index before parsing. No independent wall-clock AX timestamp exists in the schema, index or forest. This verifies ordinal association only. It cannot rule out lag within an observation.
* Require a single containing window on display 0, then one visible containing node advertising click or long-click as appropriate. Require it enabled and non-password. Use its own text then content description with outside whitespace stripped. Require agreement under NFKC, whitespace normalization and case folding when both are present, and a unique label among visible nodes. Reject absent or conflicting names, labels without letters, controls, delimiters, URLs, email, ID-like strings, ellipses, unmatched double quotes or over 80 characters. No resource names, propagated child labels, guesses or geometric tie breaks. The preliminary 43-screen audit exposed a dotted identifier and an unmatched quote. Both were excluded before model output. One failed tap excludes the screen. Cases list all failures in temporal order.
* Before model use, the PNG check was corrected to fully decode after EXIF access because Pillow requires verify immediately after open. The repeat audit passed. The hashed inventory is under results. Per-tap hashes, names and prompt bytes remain private.

## Redacted before and after

Each example starts with the same prior event in operation-only Q4, shown as `1. {"action":"click"}`. The coordinates and name below are redacted. The outcome placeholder is deliberately unfilled. O and NO illustrate syntax only. No such input was sent to the model.

```text
R
1. {"action":"click","x":<x>,"y":<y>}

N
1. click [REDACTED]

O
1. {"action":"click","x":<x>,"y":<y>}
   Outcome: <verified event outcome>

NO
1. click [REDACTED]
   Outcome: <verified event outcome>
```

Q7 would place a synthetic status key inside each JSON object. Removing that field byte-for-byte gives R. In all templates a non-tap such as `2. {"action":"wait"}` remains intact.
