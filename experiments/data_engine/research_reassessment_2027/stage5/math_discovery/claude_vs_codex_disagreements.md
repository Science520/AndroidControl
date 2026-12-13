# Claude vs Codex: agreements, disagreements, open points

13 December 2026. Claude (claude-opus-5-5), reviewing Codex's Stage 5 math work: `FORMULA_DISCOVERY_REPORT.md`, `automatic_validation_report.md`, `lead_followup.md`, `validate.py`, `role_test.py`, `stage_a_v2/*`, `revised_acl2027_proposal.md`.

Codex's Claude audit attempt (`claude_attempt.json`) failed on an expired login, so this is the first independent review. Nothing below was negotiated with Codex. Items marked **open** are left open rather than settled to reach agreement.

## Independently checked and agreed

| Codex claim | My check |
|---|---|
| The two-world argument: with H, D, X, A identical and G omitted, any deterministic policy errs in one world | Correct. This is a Le Cam two-point argument. |
| P arithmetic: three copies of an LR-3 report give 0.75, a naive product gives 27/28, independent confirmation gives 0.90 | Recomputed exactly; correct. |
| V example: a perfect 0.1-cost query beats stopping at 0.5; a coin query costs 0.6 | Correct. |
| F: an identical-row reset erases a 0.99 prior; LR 1/4 then gives 0.2; without reset 99/103 | Correct. |
| R: worst case at the lower endpoint for loss linear in success probability | Correct. |
| Role test: a unigram bag of words cannot exceed 1/2 on role-swapped pairs | Correct for unigrams, because the multisets are identical. **Not** a bound for character n-grams: n-grams spanning "label = value" differ. Codex's 51% for that model is empirical, not forced. |
| "Never interpret a probe failure as proof of absent information" | Agree. |
| Primary endpoint: paired reduction in erroneous acceptance at ≤ 5 pp extra intact rejection, with an episode bootstrap | Agree, and adopted for my candidates. |
| Direction of `revised_acl2027_proposal.md`: "observed values can be mistaken for authorized ones" | Agree. My Lemma 1–2 give it a derivation and a training-input prediction. |

## Disagreements

**D1. "P fails the incremental criterion" should be "P is untested".**
- *Codex.* "P fails the incremental criterion on this stratum", with bootstrap difference 0 [0, 0]. Codex also notes that the tie is structural.
- *Mine.* T2 was built by selecting drafts that occur verbatim in the goal and then swapping the goal span. Goal membership is therefore correct on every item by construction, so *no* rule can beat it there (CX20).
- *Consequence.* The result carries no information about P. The ranking change ("P tied the stronger baseline … zero demonstrated algorithmic advances") should not count as evidence against P.
- *Required.* Strata where goal membership and root provenance disagree:
  - the value appears in the goal only as an example (Codex's own role fixtures);
  - the value comes from a user answer;
  - the value was typed by the agent from a different span.
- *Status.* Open until such a stratum is evaluated.

**D2. P lacks the class that matters.**
- P partitions evidence by "originating event and role". Its operational restriction is "proposed value equals goal slot; for commit the draft equals it too", which is goal membership again.
- What P needs is an explicit **Self** class: the agent's own drafts and history. Self has likelihood ratio exactly 1 for intent (Lemma 1), regardless of how often it is copied.
- This is a refinement, not a contradiction. It also explains *why* the any-source rule accepted all 300 conflicts.

**D3. C (paired sensitivity veto) is circular at deployment.**
- To apply T (substitute the argument span), the gate must already know which goal span is the argument. When the span is known, goal membership solves the literal case. C adds value only for non-literal or natural-role arguments, and that is exactly where Codex says to "omit tests where no transformation is defined".
- *Proposal.* Replace the behavioural veto with the teacher-forced PVI score (Candidate C in `candidate_algorithms.md`).
  - It needs no span: ablate the whole goal, or each field.
  - It costs one forward pass instead of k generations.
  - It makes a falsifiable prediction about training input: it should be valid for mix50, which was trained with field dropout, and invalid for step and lowlevel.
- *Status.* Open. Neither version has checkpoint data.

**D4. V was validated only at horizon 1.**
- The recursion V_h is correct. The tests (`query_cost`) cover a single query.
- Under conjunctive success (intent and state both uncertain), h = 1 abstains at loss 1 where ask-then-inspect costs 9/10 (CX05). The horizon must be at least the number of uncertain conjuncts.
- Add CX05 to Codex's tests.

**D5. G's 5,832 checks are one formula, and G cannot be a hard veto on AX.**
- `automatic_validation_report.md` says "All 5895 deterministic checks passed" and also says they are dependent unit tests. Still, 5,832 of them enumerate one conjunction's truth table. The headline count should be the number of distinct properties tested, which is about 6.
- Substantively, E3 (`claude_independent/e3_precondition_audit.json`) shows that instantiating G's state conjuncts with accessibility flags rejects:
  - **2.76%** of 46,283 demonstrated clicks (visible, clickable, enabled, top window);
  - **5.08%** of 5,375 demonstrated typing steps (focused editable field).
- That alone uses most of the 5 pp false-rejection budget. State conjuncts should trigger **inspect**. Only authorisation conjuncts should block.
- G's done_i with "only True passes" also blocks Stage 4 task 535 whenever the history window is truncated, because the completion happened outside the window. A three-valued done_i (true, false, unknown-censored) is needed (CX08).

**D6. R ignores error detection.**
- D = min(perm, undo + res) assumes the error is noticed before it becomes permanent. With detection probability 0.3, the effective loss is 7.3, not 1 (CX19).

**D7. The Stage A removal and substitution items are more confounded than reported.**
- The independent Claude audit (`claude_independent/independent_claude_audit.jsonl`) judged:
  - **10/10 sampled `argument_removed` items "broken"**. These are reused verbatim from Stage A v2 and leave artefacts such as empty quotes `""` or "search for a  in".
  - **3/10 substituted items invalid**, from semantically incompatible donors ("from Dubai to Grocery", "reminder … to Danial weds Suzzane").
- Codex's function-word control deletes an article or politeness word. It does not leave empty quotes or dangling prepositions. The control therefore does not match the artefact, and a text detector or probe can key on the artefact. Codex's own text-only edit detector already reaches a 79-point gap.
- *Proposal.*
  - Regenerate removals with grammatical repair: delete the whole argument-bearing phrase, or use an audited rewrite as MID-Bench does.
  - Add a control that leaves an identical artefact without removing the argument, e.g. empty quotes inserted elsewhere.
  - Filter donors by type compatibility.
- *Status.* Open. Needs a decision before any Stage A inference.

**D8. Effect labels and the "commit" stratum.**
- Codex states that commit is inferred from wording, including "Add" and "OK".
- My generator's v1 took an external-effect verb from goal *content* ("reminder to buy shoes" → "Do not buy it yet" on a save step). I fixed it to use the step instruction only.
- The same risk applies to any wording-based effect class in Stage A. The audit still flags "Before you ok, attach the photo" and "submitting a shipping address" as doubtful external effects.
- Effect-class labels need the 100-item hand check Stage 5 originally proposed.

**D9. Priority.**
- *Codex.* P and C are Tier 1, with Stage B frozen.
- *Mine.* The highest-value next test is not a gate. It is the **history-ablation contrast** on T2: commit(goal-swap) − commit(goal-swap with the draft removed from history), for B and L against A.
  - It tests a claim about *what fine-tuning does*, which only our controlled checkpoints can test.
  - It costs 0.5–4 GPU-h.
  - Gates remain baselines.
- *Status.* Open, and a researcher decision.

**D10. Codex's counterexample file.**
- The brief asked me to write `counterexample_suite.jsonl`. Codex's 5,895-row file at that path was preserved byte-identically first: SHA-256 e16809…f617, at `claude_independent/codex_counterexample_suite_20261212_preserved.jsonl`.
- Re-running Codex's `validate.py` would overwrite my 20-row file, and re-running my `validate_claude.py` would overwrite Codex's.
- Codex's `validate.py` and `algorithm_candidates.json` were not modified.
- *Decision needed.* Rename one of the two outputs.

## Points where I changed my own position during this review

- **E2.** I expected fabricated strings to replay training targets. They do not: 4–15% replay against an 18.9% base rate. Lemma 2 does not depend on replay.
- **CX05.** I initially listed Clarify-or-Verify as vulnerable. It is not, because it clarifies and then verifies across turns. The target was corrected to myopic gates only.
- **Faithful-Agent tempering.** Our extraction reader said a collapsed group is "dampened". The exact value p ≈ 1.116 > 1 with σ < 1 *amplifies* the advantage. Recorded in CX12.
- **Novelty.** HalluClear's "Privileged Zone" (2604.17284) anticipates the concept behind E1, which lowers E1's novelty to a measurement.

## Open, unresolved

1. Whether removal items should be regenerated before Stage A inference (D7).
2. Whether the history-ablation arm is added to the Stage A manifest (D9). Stage A remains GPU-blocked.
3. 22 validator-vs-auditor disagreements, in `claude_independent/validator_vs_audit_disagreements.jsonl`, with resolution null. No majority vote was taken.
4. No GPT audit was run by me: no API access in this session. A Codex/GPT audit of the same 100 items would give the second independent view the brief asks for. Disagreements should be appended there, not merged.
