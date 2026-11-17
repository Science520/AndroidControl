# B1 failure analysis
The frozen checkpoint produced strict JSON for all 32 saved validation predictions (5 episodes). It matched the demonstrated action class on 17/32. Always predicting the training-majority action, gesture, would match 22/32. Compared on the same records, B1 gains 5 non-majority classifications and loses 10 majority classifications. The comparator has no coordinate or text policy.

Balanced accuracy **39.89%**; macro-F1 **34.67%** over classes with observed ground truth. Undefined precision/recall is blank in [per-class metrics](b1_per_class_metrics.csv); all seven schema classes appear in the [confusion matrix](b1_confusion_matrix.csv). No inference on the other 17 validation records.

| Action | Train (478) | Full validation (49) | Scored truth (32) | Scored prediction |
|---|---:|---:|---:|---:|
| gesture | 351 | 34 | 22 | 17 |
| type | 51 | 7 | 5 | 9 |
| back | 4 | 1 | 0 | 0 |
| home | 15 | 1 | 0 | 0 |
| enter | 4 | 1 | 1 | 0 |
| complete | 52 | 5 | 4 | 6 |
| impossible | 1 | 0 | 0 | 0 |

**Parameters.** Among the 12 correctly typed gestures, mean normalized Euclidean touch/lift errors are 0.2851/0.3771. Subtype counts (the original 0.04 displacement threshold) and typed-field results: {'typed_mismatches': 4, 'tap -> tap': 10, 'swipe -> tap': 2}. Wrong action classes are never counted as parameter successes. Commands without arguments have no coordinate/text error. Strict parsing the raw outputs reproduced every saved parsed value; no missing, extra, invalid or out-of-bounds fields. [Gallery](b1_error_gallery/index.html) shows the original screenshots and both actions for every nonidentical action. Differences do not establish failed real interactions.

**Normalization.** The frozen adapter reverses source (y,x) once to (x,y) and rounds to four decimals. Maximum observed rounding error per axis: 0.000050; far smaller than the mean endpoint errors. Recomputed touch distances match saved metrics. Signed mean prediction-minus-source offsets: {'touch_x': 0.052075, 'touch_y': 0.17647500000000002, 'lift_x': 0.07781666666666667, 'lift_y': 0.2734166666666667}. No evidence here of a systematic adapter axis swap. AITW gesture collapses taps/swipes into one class; action-type accuracy masks subtype errors. Only one source schema participates.

**Learning and selection.** Initial validation loss 1.320904. Step/loss: [(120, 0.5484631169948754), (240, 0.5399202614392167), (359, 0.5388900502512791)]. Mean training loss by step windows: [(1, 120, 0.6395584178060137), (121, 240, 0.5229213740783355), (241, 359, 0.4963186877728792)]. Step 359 minimized validation loss, not action accuracy. [Every logged step](learning_curve.csv). Generation was saved for the selected adapter, not all checkpoints. Validation loss fell; no late validation-loss reversal establishes overfitting. Token-level loss under teacher forcing and decoded-action accuracy measure different outcomes.

**Limits on attribution.** Imbalance explains the strong majority comparator, but cannot alone explain which individual examples failed. Per-app correct/total: {'com.android.chrome': (9, 14), 'com.google.android.googlequicksearchbox': (4, 12), 'com.android.vending': (4, 6)}. Only five validation episodes supplied these observations; app, episode, goal and screen difficulty are confounded. Training had 53 episodes. Neither sample-size effects nor cross-app generalization can be isolated without additional episodes and controlled comparisons. The source instruction is an episode goal reused over steps: history or state ambiguity is plausible. These offline errors cannot separate instruction understanding, partial observability and visual grounding. Output serialization failure is ruled out for these 32 outputs; predicting the right action and parameters remains the problem. No online success, held-out test accuracy, or causal attribution is claimed.

Inputs: saved selected predictions joined by exact source ID to frozen validation rows; parser and target functions taken from frozen training code. All B1 seal entries and three checkpoint component manifests were hash-checked. No retraining, new generation, or changes to historical evidence.

**What the four text mismatches mean.** Two were small transcription differences: the Subway query gained a question mark and the Boston–Zurich query changed capitalization. Two substituted different goals: a US-dollar exchange-rate query became “news in argentina”, and a Mexico City–Boston flight search became “Find the nearest grocery store”. The second pair is direct evidence of content errors that output syntax cannot explain. The first pair should remain exact-match errors without being described as proven task failures.
