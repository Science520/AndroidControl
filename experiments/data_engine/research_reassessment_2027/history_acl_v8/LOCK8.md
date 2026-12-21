# v8 prospective record coverage study

This protocol follows the owner's approvals in AUTHORIZATION.md. The earlier v7 data and reanalysis are exploratory for this design. They are excluded from all new C estimates except the existing complete and deletion weights. No earlier result is reclassified. The coverage table is a hypothesis about field presence conditional on the declared type, not a model of field values. In particular, without an occurrence of a displayed type requiring an argument the deletion row cannot exclude any presence rule. With that occurrence and nonempty extra fields the four candidate rules give these predictions.

| Training support | Compatible rules among instruction, visible, union, intersection |
|---|---|
| H | all |
| H and deletion | instruction, union |
| H and insertion | instruction, intersection |
| H, deletion and insertion | instruction |

Displayed keys default to instruction keys when the type is absent. A single displayed occurrence suffices to distinguish rules. Repeated conflicting corruptions do not define a unique displayed set. The prediction is about discrimination on support with a single occurrence or concordant occurrences. Cross-corruption behavior is empirical. No claim of mechanism follows from passing a test.

## Inputs and integrity

Strict eligibility left zero new AndroidControl episodes. By explicit owner decision use R as primary, with Q1–Q12 naming conditions on R. No secondary Q panel. No new-panel or unseen-task claims. R contains 277 screens of which 272 have at least one click or long press. Only those screens contribute to B1 and Q10. Retain every eligible reply and seed. No sealed data, extra seeds, interim selection or outcome-dependent changes. Bind checkpoints, optimizer state and image cache indices to manifest.json. Pixel digests verified on load. Strict v7 JSON scorer, duplicate rejection, cap 96, greedy, normalized distance ≤ .14. Invalid outcomes remain in denominators. Extra can coexist with missing. Also report status, wait, declared type matches, surplus on argument-free declarations and completion lengths in generated tokens including EOS. Group error counts by displayed declared type including a separate undeclared group. Split estimates are descriptive.

Record map, order, RNG seeds and renderers are defined by render8.py and prepare8.py. X adds status ok. X prime (I) samples a pair from status, note, source, id, timestamp, confidence per record. X double prime (U) uses result, comment, step, duration. Xs (V) uses one plausible key specific to each type. P drops y only for click and long press. F and G are type-only and full function records without a log key. M prefixes the non-executable log label. S varies order and spacing while preserving the parsed object. The same input ordering and batch cuts apply to every shared condition. Each contiguous block is an exact multiple of its respective batch size. No label, image or goal change across training arms. No held-out perturbation syntax or extra key appears as a record key in training. No gold label goes to the evaluation worker.

## B. Locked diagnostic, no outcome-based gate on C

Use all 30 v7 continuations, seeds 5106–5115. B1 P, B2 F, B3 G, B4 U, B5 V use e requests with e logs where defined. Each common block has 1,380 examples at batch size 12. In complete only, repeat Teeb, Tkeb, Teep, Tkep with a finite per-type JSON trie adapted from v5, then with one explicit argument sentence. Each baseline has 1,104 rows in batches of eight plus four rows in one batch. The grammar discretizes coordinates to hundredths and restricts text and app names to training strings. This stronger restriction is a limitation. Total 63,560 generations. Use prior v7 development checks on the same 30 unmodified adapters. Stop if more than three fail. All other checks are descriptive.

E-B1 measures mixed minus complete M for B1 and B2 separately with a one-sided 95% Clopper–Pearson reference upper limit (reply independence is hypothetical). E-B2 measures the surplus contrast in B4 and B5. E-B3 uses B3 agreement against the prior six H cells and its closest JSON Heeb cell by arm. E-B4 compares M, agreement and extra with earlier v7 mixed in the same four cells. Report changes in batch composition. Mixed ≤1% while control omits on both probes supports transfer. Retaining at least half of a positive control on a probe supports corruption specificity for that probe. If these overlap report ambiguity. Record STAGE_B.md before C. The B result cannot select C arms.

## C. Five-arm factorial

Use ten v7 parents, seeds 5106–5115, at step 1,500. Preserve v7 optimizer, RNG state, q/v LoRA rank 8 alpha 16 dropout 0, AdamW at 2e-4 peak, linear horizon 3,999 with 40 warmup steps. Train insertion, both and sham for 6,000 exposures each. Reuse v7 complete and mixed (called deletion here) at step 3,000. All runs use the same examples and order, complete labels and aa, ak, ka, kk exactly once per update. Reuse the v7 balanced diagonal/off-diagonal corruption mask. Insertion uses two H and two I examples, sham two H and two S, both two H and two corrupted examples. Each displayed record in a both corruption independently draws T or I at equal probability. Empty histories and unchanged forms count toward exposure. Record effective dose per seed.

Q1 Heeb, Q2 Hkep, Q3 Teeb, Q4 Taab, Q5 Tkeb, Q6 Iee, Q7 Xaa, Q8 Uee, Q9 Vee, Q10 Pee, Q11 Fee, Q12 Mee. Default JSON except prose Q2 and the specified functions. First 16 C development cases with Heeb/Hkeb appended. Require at least 31 valid, 18 agreements and ≥30% click agreement out of click references as a descriptive capability flag. No exclusions. Per adapter 3,336 rows in batches of eight and 15 in batches of three. Total 167,550 generations, 180,000 exposures.

## Decisions

Report mean and median over seeds after averaging paired cells and screens within each seed. Two-sided paired Student 95% intervals and p values. Zero variance gives p=1 for a zero difference, otherwise p=0. Report exact two-sided sign flips separately. For each primary contrast resample seeds and whole episode, template or app-set clusters independently 20,000 times, keeping episode weighting and pairing. Bootstrap percentile limits are secondary except where specified for preservation. No subgroup rescue.

Family 1 uses Holm at .05 across three tests and requires a 95% interval excluding zero. 1a is Q6 surplus insertion minus complete, predicted negative. 1b averages Q3 and Q4 M for insertion minus half complete. Positive supports corruption-specific behavior, negative broader transfer. 1c averages Q6 and Q7 surplus for deletion minus half complete, predicted positive.

Family 2 uses Holm at .05 across four tests with a negative upper confidence endpoint required. In each of Q8–Q11 test error in both minus half complete, using surplus for Q8 and Q9 and M for Q10 and Q11. All four must pass for the joint transfer claim. Failure to pass does not demonstrate absence of transfer.

Family 3 is an intersection-union requirement. For insertion, both and sham versus complete, lower paired 95% limits on Q1/Q2 agreement must exceed −1.25 pp. A pass with a failing template lower limit is uncertain. Failure to establish noninferiority does not alone demonstrate harm. No joint preservation claim if any arm fails.

Flag confounding by generic augmentation if sham cuts Q3–Q5 omission or Q6–Q7 surplus by at least half of complete with a change interval excluding zero. Suppress corruption-specific attribution in this case. If both exceeds 1% omission on Q3–Q4 and deletion is ≤1% flag dose sensitivity. Report each arm even if checks fail. Seed variance, rare errors and only 58 templates limit power. The external power projections depend on v7 baseline rates and are not guarantees.

## D. Conditional non-Qwen replication

Use owner-approved SmolVLM2-2.2B-Instruct with SmolLM2 decoder. Separate technical manifest and D-specific code committed before its first fit or decode. Use v4 C development gate with 200 no-log and 400 H examples per answer key a and k. Require ≥95% validity, ≥30% click agreement and agreement ≥47.5% without histories or ≥54.6667% on H (219/400). Initial 3,200-exposure pilot, one independently initialized 3,400-exposure calibration if needed. Stop D if second gate fails. Never use R for calibration. If passed, five fixed parents 5106–5110 to 1,500, then complete, deletion and both for 6,000 examples each. Same Stage C cells and checks. D examines positive control omission Q3–Q5, deletion ≤1%, H preservation lower bound above −1.25 pp, 1c and direction of Q6 both versus complete as an analogue only. A literal 1a requires an insertion-only arm absent from the proposed D design. No claim of exact replication of 1a. Do not pool model families.

## Resource envelope and operations

Use only the registered unmodified selective controller and preflight, leases, immediate per-job restoration, independent witness and signed identity checks. Stop on technical failure, failed restoration, exhausted reserve, STOP_AFTER_PHASE or deadline. Technical amendments require a new commit before resumption. Preserve generated rows. No extra scientific runs. The per-stage ceilings for exposures, generations, GPU hours are B (0, 66000, 7), C (180000, 190000, 40), D (130000, 60000, 35). Require the merged ceiling from AUTHORIZATION.md as well. All logs, prompts, checkpoints and raw replies stay private. Only aggregate editorial reviews go to detached Codex jobs.
