# Prospective v9 design

See protocol9.md for the exact scope of the initial freeze and the deferred readout. The following design is transcribed from the owner-supplied plan. Only the non-optional limits apply. Stage 3 is a plan pending its own lock.

## 3. Stage 1. Evaluation only, existing v8 adapters, panel Q (exploratory)

Q has been used, so nothing here is confirmatory.
1. All 50 v8 adapters on D, Hs, Ts, XT, X1, X2, C1, C2, with margins held as specified in protocol9.md.
2. Full adapters with the open grammar on Q3–Q9.
3. The two stored SmolVLM2 pilots on three type-only development conditions, 200 screens each, to see whether they omit arguments at all.

Questions, each with the result that would count against us:
- Does a type-only log beat no history (T versus D)? If not, dropping such logs is the better fix and the paper must say so.
- Does Full omit less on Ts than on T? If not, the token-match explanation is weakened.
- Do Insertion and Both still reject surplus keys on X1 and X2? If not, v8's "unfamiliar" result depended on position.
- On C2, does the model use the renamed keys? If it uses the old ones, it follows a memorized schema, and "instruction rule" must be dropped.

## 4. Stage 2. Confirmation on Qwen2.5-VL-3B (primary)

Eight **new** seeds, 5116–5123. Train eight new parents to step 1,500, then eight arms per parent (Full, Deletion, Insertion, Both, S, Sw, So, SC), 6,000 exposures each. Evaluate on Q2 with Q1–Q9, XT and Ts plus the 32 development prompts. T is the mean of Q3, Q4 and Q5. X is the mean of Q6 and Q7.

**Primary family, Holm over four, two-sided paired t over seeds, interval excluding zero:**
- A1. Deletion − S, omission on T. Predicted < 0.
- A2. Insertion − S, surplus on X. Predicted < 0.
- A3. Deletion − S, surplus on X. Predicted > 0.
- A4. SC − Sw, omission on T. Predicted > 0. This is the mechanism test. If breaking the log-to-answer token match is why Sham works, restoring the match should bring omissions back.

The dissociation claim needs A1, A2 and A3. The surface-match claim needs A4 and stands or falls separately.

**Secondary, Holm within each group:** the 2×2 of spacing and order on T and on X; κ deferred with the margin readout; Both − S on Q8, Q9 and XT. Report Insertion − S omission as an estimate. Eight seeds cannot establish equivalence.
**Preservation:** lower 95% limit of agreement on Q1 and Q2 above −1.25 pp versus Full, for each of Deletion, Insertion, Both and S.
**Always report:** agreement after the key filter, the open-grammar baseline, crossed seed × template and seed × app bootstraps, leave-one-seed-out ranges, results split by whether the type is displayed, and development-check flags (exclude no one).

Power from v8 seed SDs with n = 8, before Holm: A1 0.99, A2 > 0.99, A3 0.96, preservation at a true difference of zero 0.91. A1 has only 0.58 if the true effect is half as large. A4 has no prior estimate.

## 5. Stage 3. More models

Fixed list and order. Report every family that is attempted, including failures. Never choose families by outcome.

| Order | Model | Decoder | Status to verify first |
|---|---|---|---|
| 1 | `HuggingFaceTB/SmolVLM2-2.2B-Instruct` | SmolLM2 | On disk. Failed the v8 agreement gate, valid JSON ≥ 99.75%. Field-presence endpoints only |
| 2 | `zai-org/GLM-4.1V-9B-Thinking` | GLM-4-9B-0414 | MIT. `glm4v` is in the installed transformers 5.4.0. Disable thinking and train on bare JSON |
| 3 | `google/gemma-4-E4B-it` | Gemma 4 | Apache-2.0. Card states UI understanding and pointing. Needs newer transformers than 5.4.0, so use an isolated environment |
| 4 | `ByteDance-Seed/UI-TARS-1.5-7B` | Qwen2.5 lineage | On disk, passed the earlier development gate. Label it same-lineage. It never counts as a non-Qwen replication |
| Optional 5 | `mistralai/Ministral-3-8B-Instruct-2512` | Ministral 3 | Apache-2.0. Ships FP8 weights. Verify a BF16 load and LoRA support |

Not in this round: `Molmo2-O-7B` and `Magma-8B` need remote code or a custom fork, which the project does not run without a code audit and explicit approval. Gemma 3 4B already failed. Qwen3.5-9B (on disk, passed earlier) is a fallback only if UI-TARS cannot be loaded.

For each model, pin the revision, record file digests, license, decoder evidence from the official config, chat template, end-of-turn token, visual token count, image size and LoRA target names (language decoder q/v only). Keep the 0–1 coordinate format. Preserve the aspect ratio. v8's 384×768 resize for SmolVLM2 did not.

**Two-part gate on development data only, after a 3,200-exposure pilot.**
- *Field-presence gate* (admits omission and surplus endpoints): at least 95% valid replies on complete logs, **and** at least 5% omission on type-only logs or 5% surplus on status logs. A family without errors is "uninformative", not a failed replication.
- *Agreement gate* (additionally admits preservation claims): the v4 thresholds, unchanged.
- One calibration is allowed. It must change something that could matter, fixed in advance: learning rate ×0.5 or ×2, or image resolution. Changing exposures by 6% is not a calibration.

**Study per admitted family.** Six seeds (5116–5121), arms Full, Deletion, Insertion, Both and S, 6,000-exposure parents and 6,000 per continuation, on Q2 with Q1, Q3, Q4, Q6, Q7, Q8, XT and D. Here T is the mean of Q3 and Q4. Test A1, A2 and A3 with Holm within the family. Do not pool families. Say "replicates in family F" only if all three pass, and report k of K. Preservation power with six seeds is about 0.77, so call an inconclusive result inconclusive.

## 6. What may be claimed

| Outcome | Allowed claim |
|---|---|
| A1–A3 pass on Qwen and in at least two non-Qwen families | The two directions of field error are learned separately, beyond a content-preserving control, in the tested families. ACL Long is defensible |
| A1–A3 pass on Qwen only | The same claim for one model. Target ACL Short or Findings |
| A3 fails | Drop the dissociation. Report own-direction effects only |
| A4 passes | Sham's benefit depends on log-to-answer surface match. Fails: report Sham's effect as unexplained |
| κ interval excludes 0 | Additive evidence combination is rejected for these keys |
| T is not better than D | State that omitting type-only logs is the simpler fix |

Never claim task success, a deployment benefit over the key filter or open grammar unless measured, transfer to "GUI agents" in general, or a learned "rule".

## 7. Budget to be authorized by the owner

Estimates use measured v8 rates on Qwen2.5-VL-3B (0.281 GPU-s per training exposure, 0.287 GPU-s per reply) and SmolVLM2 (0.107 and 0.090). Rates for 7–9B models are **assumed** at 2.5× the 3B rate. Replace them with measured rates after each pilot, and stop if a family's projection exceeds its ceiling.

| Stage | Training exposures | Generations | GPU hours |
|---|---:|---:|---:|
| 1 | 0 | 145,000 | 20 |
| 2 | 432,000 | 290,000 | 75 |
| 3, SmolVLM2 | 225,000 | 104,000 | 15 |
| 3, GLM-4.1V | 225,000 | 104,000 | 80 |
| 3, Gemma 4 E4B | 225,000 | 104,000 | 60 |
| 3, UI-TARS | 225,000 | 104,000 | 80 |
| **v9 total** | **1,332,000** | **851,000** | **330** |
| Optional Ministral 3 | 225,000 | 104,000 | 80 |

Conservative charges before v9: 982,808 exposures, 1,152,104 generations, 219.01 GPU hours. No borrowing between stages. Log margin forward passes separately (ceiling 700,000) and charge their GPU time.
