# Counterfactual context pilot v1

29 November 2026. Outcome-blind selection from existing publisher demonstrations in the matched AndroidControl and GUIOdyssey train/validation files. Target: 800 source groups, at most one anchor per episode (400/100 AndroidControl train/validation; 200/100 GUIOdyssey). Actual counts are in audit/pilot_statistics.json; never fill a quota from held-out or duplicate-quarantined episodes.

Each variant embeds original G/H/I, transformed G/H/I, immutable target action, original ID, dataset/episode/split, screenshot path and SHA-256, source-file hash and provenance, transformation parameters, expected-decision caveat, evidence level, validation status and availability. Images remain original files referenced by path/hash, not edited copies. Original demonstrations are source-verified, not newly human-approved. Original action is retained as a reference even when the visible input no longer uniquely determines it.

## Taxonomy

| Category | Admission rule |
|---|---|
| Valid original context | Original publisher fields and action match the prepared source, image hash verified; no claim of independent human re-review |
| Missing context | One/multiple fields removed, or explicit [MISSING] marker; missing history differs from a genuine empty history at episode start |
| Redundant context | Exact repetition or explicit cross-field copy; natural lexical/argument metrics stored separately from sufficiency |
| Contradictory context | Unique action argument changed, or stored historical action replaced; identify precisely what contradicts the source and what remains unknown |
| Visually inapplicable | Requires evidence that the instructed object/function is unavailable in this state; cannot be inferred merely from a different episode |
| Visually plausible, semantically incorrect | Both executability and inconsistency with a protected task must be independently supported |
| Ambiguous or unverified | Alternative may be valid, state evidence incomplete, or remaining context does not identify a unique action; never force into correct/incorrect |

Construct all seven nonempty missing-field subsets, three single-field marker variants, within-I repetition, and I appended to G as an artificial redundancy control. Argument corruption applies only to a nonempty typed string of length ≥2 with one exact occurrence in the field; deterministic reversal (append x only for palindromes) changes the argument without borrowing another episode. It is an explicit source-action conflict, not a naturalistic near-miss or proof of semantic wrongness. Reversed strings may be conspicuous; exclude this template from claims about plausible misinformation. Incorrect goal variants may be legitimate changed requests and therefore have no fallback-action supervision.

Wrong-history variants replace the last recorded action type with back (or home if already back). This proves a false statement about the demonstrated prefix; it does not prove the next action should change or that history contradicts I. Goal–I argument conflicts are explicitly marked when each contains the same original literal argument and one is changed. History–I semantic conflicts require a review of the causal state, not just differing action types. The initial release keeps such unsupported cases unresolved.

No random field pairing is declared wrong. No invented target box, element ID, executable region or semantic embedding score is supplied. All masks, transformation families and label-derived statistics are evaluator-only.

## Review and provenance

Use the two saved Project 12 visual-target approvals as localization evidence only. They label alternative intents as valid on the same screen and mark functional regions unassessed. Project 9's local snapshot contains no submitted annotations; Project 13 is a synthetic schema test. Preserve those limitations and every source record. New review tasks are prepared in human_review/; nothing is uploaded or changed in existing projects.

Independently assess source validity, alternative visibility, executability, protected-goal violation and remaining-view sufficiency. A masked-view task must hide original I/action/boxes from the sufficiency reviewer; later adjudication can reveal the source. Use two reviewers, record disagreement, and accept unknown. A separate upload decision is required by the user's instruction.

## Scope and split policy

All variants inherit the original episode split. Entire matched training episodes connected to validation by exact RGB equality or 256-bit dHash distance ≤2 are quarantined; the perceptual criterion is conservative and not semantic equivalence. Dataset-specific image audits include every GUIOdyssey dev-episode screen, not just the five scored steps. No sealed examples enter selection. Probe and annotation-review episodes are excluded from pilot training. Analyze datasets separately; audit cross-dataset duplicates before any future pooled training.

Natural redundancy metrics are measured before new checkpoint outcomes. Exact argument availability, app-name overlap, lexical overlap and history repetition are descriptive; history prediction must be evaluated out-of-episode. Semantic overlap and functional equivalence remain null without validation. Artificial redundancy controls never establish natural H4.
