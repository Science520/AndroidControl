# Existing checkpoint pilot: exact-prompt retrospective reuse

29 November 2026. This saves compute by joining the newly hash-selected pilot to unchanged archived predictions. Zero new generations, zero GPU-hours. These validation outcomes were observed in Stage 3; this is not a prospective replication or a result on the newly created conflicts. The model/input pairing must match exactly; otherwise no cached prediction is used.

I0 = screenshot only; I1 = screenshot + goal; I2 = screenshot + goal/history. Original demonstration agreement under missing information is reported without claiming that the action is identifiable. One original per episode; average three seeds per episode, then 10,000 percentile bootstrap draws over episodes. SciPy bootstrap seed 20261129. Point estimates and intervals are conditional on these three existing checkpoints.

| Model | Cell | Episodes | Accuracy % | 95% episode interval | Seeds % |
|---|---|---:|---:|---|---|
| mix50 | I0 | 100 | 24.3 | 17.0–32.0 | 25.0, 25.0, 23.0 |
| mix50 | I1 | 100 | 43.0 | 34.0–52.0 | 42.0, 40.0, 47.0 |
| mix50 | I2 | 100 | 43.0 | 34.3–51.7 | 41.0, 44.0, 44.0 |
| lowlevel | I0 | 100 | 18.0 | 11.0–25.3 | 18.0, 18.0, 18.0 |
| lowlevel | I1 | 100 | 39.3 | 30.7–48.3 | 41.0, 38.0, 39.0 |
| lowlevel | I2 | 100 | 43.0 | 34.0–52.3 | 42.0, 44.0, 43.0 |

Source hashes, exact prompts and adapter hashes passed in scripts/reuse_checkpoint_predictions.py. Full records: data/reused_predictions.jsonl. The pilot is a retrospective, hash-selected subset, not a fresh held-out split. These are clean matches to the archived input protocol, not claims of clean training-image exposure: original checkpoints retain any near duplicates detected by the new audit. Do not interpret differences between these subset means as a new H4 test. New conflict, near-miss, native/full-context and GUIOdyssey cells remain unevaluated; Stage 3 contains the full native-condition reference.

Exposure audit: 2 of the 100 selected AndroidControl validation anchors have a threshold-near match in the original checkpoint training subset. IDs: ac:10497:2, ac:15841:5. No new-training claim is based on these reused results.
