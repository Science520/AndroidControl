# Critical review of relational utility

Short version: **replace it as the paper's central hypothesis.** Keep the mined pixel-level contrast groups as a small evaluation slice.

## 1. Is relational utility a novel contribution?

As an intuition, partly. As a formal object, others have reached it first and with stronger machinery: interaction-aware influence functions (arXiv 2605.15675, preprint) add a pairwise curvature term to additive influence and find similar same-class pairs redundant and similar cross-class pairs complementary. GRASP (EMNLP 2026), Tensor Network Datamodels and second-order group influence (ICML 2020) work on group effects. What nobody was found doing is valuing *known* sibling groups (same screen with different instructions, paraphrase sets) jointly. That gap is real but narrow, and it only matters if such groups exist in quantity and co-selection helps. Neither holds in our data.

## 2. Closest literature

Interaction-aware influence (2605.15675); TSS/TSS++ (2602.03103; true versus alternative instruction for one input, per-example); D2 Pruning (message passing between examples); COINCIDE (EMNLP 2024; cluster-level transferability); LESS (ICML 2024; states that it ignores interactions); for GUI specifically, GUI-Primitives (EMNLP 2026) uses same-screenshot minimal pairs for evaluation only. See `literature_review.md` for links and verification status.

## 3. Why the first utility probe lost to random

Measured causes, in order of likely weight:

1. **It ranked and took the top.** The score was applied as a deterministic top-k with a redundancy filter. At 2–10% this destroys coverage, the failure pattern reported for score-based selectors generally (coverage-centric selection; COINCIDE; additive influence below random at 5%).
2. **Two of its components are harmful on their own.** Selection by difficulty was 30–35 points below random at 2–10% and diversity 15–28 points below. Influence correlated −0.40 with difficulty.
3. **The relational component was mostly noise.** 98.6% of same-state candidates rested on embedding similarity. On pixel-level states, 80% of contrast pairs are launcher screens with two "open app" actions. Pair completion therefore pulled in a narrow, repetitive slice.
4. **The quality component carried no signal** (within noise of random alone).
5. **Pair preservation by itself was neutral** (−0.6 to −2.0 points, intervals including zero), so the relational structure neither helped nor hurt; the damage came from the scoring.

## 4. Is the current relation definition scientifically meaningful?

Only at the pixel-level tier, and there it is mostly sound: you approved 40 of 44 same-screen, different-target candidates. The embedding-only tier is not a state relation and should be dropped. "Paraphrase" as mined (similar wording, equivalent action) is weak because generic strings such as "click on the search bar" recur on unrelated screens. "History-dependent" candidates did not behave as such: history resolved 73–85 of 1,395 pairs.

## 5. Can useful relations be extracted without authoring instructions?

Yes, but few: about 1,600 state groups with a tap-versus-tap contrast across episodes, 52 paraphrase pairs on identical screens, 40 two-by-two groups. The one relation present on every step is different: **each action comes with both a goal and a step instruction**, and with its own history. That is a relation between views of one example, not between examples, and it is what the recommended direction exploits.

## 6. Pairs or higher-order groups?

In a two-by-two group every pair is either a paraphrase pair or a contrast pair, so pair-preserving and individual selection choose among the same six subsets (shown earlier). Higher-order structure would need groups larger than four, of which there are about 20 at pixel level. The question cannot be answered with this data.

## 7. Would influence functions or gradient interactions give a more principled estimate?

More principled, yes: LESS-style projected LoRA gradients give per-example influence at one backward pass per example, and the same projected gradients give the Gram matrix for pairwise terms. But three verified cautions apply: LESS ignores interactions by construction; "Do Influence Functions Work on LLMs?" reports poor performance in most settings; DATE-LM (NeurIPS 2025) finds no attribution method dominating simple baselines. And with about 2.95 valid actions per step reported for mobile tasks, a loss-based value is biased against valid alternatives. I would not build the paper on it. As one extra baseline it is reasonable if time allows.

## 8. Can marginal validation utility be defined without test data?

Yes. Split the official validation episodes into a development half and an evaluation half (done before), or better, hold out a fold of train episodes: the pilot used 2,735 held-out episodes and got intervals of about ±0.5 points. Marginal utility of a set is then the change in held-out accuracy at a fixed budget. Test stays sealed for one final evaluation.

## 9. Simplest defensible algorithm in the remaining time

Not a relational one. The simplest algorithm with positive evidence is:

1. Cross-fit two cheap predictors per step, one that sees only the screenshot and one that sees the full input.
2. Label a step **decisive** if the first fails and the second succeeds (averaged over seeds).
3. Fill the budget from decisive steps, uniformly at random within the set.

It beat random at every budget in the pilot. Its missing control and its risks are in `recommended_paper_proposal.md`.

## What to keep from the relational work

- The pixel-level state grouping and the leakage audit.
- The 40 human-approved contrast pairs, and the roughly 1,600 natural tap-versus-tap groups, as a "same screen, different instruction" evaluation slice.
- The negative result itself: it is a clean data point that score-ranked and relation-completed selection loses to random on GUI data at small budgets.
