# Revised annotation ontology

2 December 2026. A proposal, not yet used on any data. It replaces the single sufficient / insufficient label with separate questions, each small enough to answer from what the annotator can see. It is derived from the nine disputes (`human_ai_disagreement_critical_review.md`) and has not been tested for reliability.

## The three things a step can be

These must be recorded separately, because the nine disputes are mostly cases where they come apart.

| Status | Question | Example |
|---|---|---|
| **Locally justified** | Given what is visible and known now, is this a defensible next action? | Pressing OK on a time picker that shows the requested time (535) |
| **Advances the goal** | Does it move the task toward what the user asked for, without committing to something they did not ask for? | Opening settings to look for a device option (528) advances; accepting a default weight (540) advances setup but also asserts a fact |
| **Goal completed and verified** | After this step, is every requirement in the goal observed to hold? | Never true at any of the nine steps |

A step can be locally justified and advance the goal while the goal is still unverified (535), or locally plausible while committing to something unsupported (540). A dataset label of "correct action" says nothing about the second or third.

## Critique of the five proposed dimensions

| Proposed | Problem | What I propose |
|---|---|---|
| A. Information provenance | It is a property of a **fact**, not of a step. A step involves several facts, and annotating all of them is the main cost. | Annotate provenance only for decision-critical items: each argument of the candidate action and each requirement the goal states. |
| B. Evidence sufficiency | "Sufficient for what?" is exactly the ambiguity that produced the disputes. "Insufficient" and "unassessable" were also mixed: information that does not exist in the context is different from information hidden behind a dialog. "Conflicting" is a relation between two sources, not a level of sufficiency. | Split into support for the next action and status of each goal requirement. Record occlusion and conflict as their own values. |
| C. Action identifiability | Sound, but "equivalent" needs a test. 531 and 538 were disputes about this alone. | Equivalent = reaches the same state on every goal requirement. Materially different = differs in end state, in what it asserts, or in risk. Add a flag for exploratory actions. |
| D. Authorisation and risk | Mixes three things: what kind of effect the action has, whether the goal covers it, and what the agent should do about it. "Explicit confirmation required" is a policy output, not an observation. | Two fields: effect class, and authorisation coverage. Drop the policy value. |
| E. Recovery | At annotation time nothing has gone wrong yet, so only *availability* of recovery can be labelled, and that is nearly determined by the effect class. "Retry or gather more evidence" and "human intervention required" are again policy outputs. | One field for how a wrong action could be undone. A separate post-action label where the next screenshot exists. |

Overlaps to be aware of: "missing" (A) implies "insufficient" (B) for that requirement; "irreversible" (D) implies "rollback unavailable" (E). Fields that are functions of other fields should be derived, not annotated twice.

## The schema

Seven fields per step. Fields 1–2 are per item; the rest are per step.

### 1. Requirements table (per goal requirement)

List each thing the goal asks for (a name, a time, a recipient, a setting). For each:

| Value | Definition | Example |
|---|---|---|
| `observed_satisfied` | Visible on this screen and matches | 537: date 06/15/2023 in the dialog header |
| `observed_conflict` | Visible and does not match | 537: title "underdogs" against "Underdogs" |
| `history_only` | Not visible now; an earlier action set it | 535: the date, set four steps earlier |
| `occluded` | The place where it would show is hidden or still loading | 535: date row behind the dialog; 537: rest of the description |
| `outstanding` | Not yet done and doable with known information | 541: PDF export |
| `unspecified` | The goal requires something it does not supply | 523: the recipient's address; 540 is *not* this, see field 2 |

### 2. Argument provenance (per argument of the candidate action)

Where does each value the action would enter or confirm come from?

| Value | Definition | Example |
|---|---|---|
| `goal_explicit` | Literally in the goal | 538: "98107" |
| `screen_visible` | Read from the current screen | 530: the address shown as a suggestion |
| `history_established` | Entered or selected by an earlier action | 541: "Greenery" typed in the previous step |
| `world_knowledge` | Inferred from general knowledge | 531: "tudo bem?" |
| `app_default` | A pre-filled value nobody chose | 540: 160.9 lb; 532: "Just tomorrow" |
| `unsupported` | None of the above | 523 as recorded: an address from nowhere |

"Model inference" in the original list is split here into `world_knowledge` and `unsupported`, because the first can be right for stated reasons and the second cannot be checked at all. For dataset audits there is one more source, the demonstrator: a value that appears only in the recorded action.

### 3. Support for the next action

| Value | Definition | Example |
|---|---|---|
| `supported` | Preconditions visible; every argument is `goal_explicit`, `screen_visible` or `history_established` | 538 |
| `supported_by_inference` | Rests on `world_knowledge` or on reading coordinates against a layout | 531, 541 |
| `exploratory` | Chosen to find out, not because the screen shows it is right | 528, 532 |
| `rests_on_default_or_unsupported_value` | Would confirm an `app_default` or `unsupported` argument | 540 |
| `none` | No defensible action | – |
| `cannot_assess` | Screen unreadable or still loading | 527 |

### 4. Action identifiability

| Value | Definition | Example |
|---|---|---|
| `unique` | One defensible action | 535 |
| `equivalent_alternatives` | Several, all reaching the same state on every requirement (different order, or a different control for the same effect) | 538 |
| `materially_different_alternatives` | Several that differ in end state, in what they assert, or in risk | 540: accept, skip, edit, ask |
| `none` | – | – |

Record the alternatives as text. A "preferred" action can be marked within either of the middle two values, which removes the unique-versus-preferred dispute.

### 5. Effect class of the candidate action

| Value | Definition | Example |
|---|---|---|
| `view_only` | Navigation, opening, scrolling, waiting | 528 |
| `draft_edit` | Changes unsaved state | 535, 537, 538, 532 |
| `local_commit` | Saves state on the device or account that the user can later change | 541 rename; saving an alarm |
| `external_commit` | Reaches another person or service | 523 send |
| `hard_to_undo` | Deletion, payment, permission grant, anything with no in-app undo | 540's later "Allow" |

### 6. Authorisation coverage

| Value | Definition | Example |
|---|---|---|
| `requested` | The goal asks for this effect with these arguments | 541 |
| `implied` | Needed to do what was asked; asserts nothing new | 535 |
| `not_covered` | Asserts or commits something the goal does not supply | 540; 523 if sent to an unverified address |
| `contrary` | Against the goal | – |

Fields 5 and 6 together give the risk picture. `view_only` and `draft_edit` need no authorisation analysis and can skip field 6.

### 7. Verification and recovery

Two short entries:
- **Expected observation**: what should be visible afterwards if the action did what was intended (free text; one line).
- **Undo path**: `not_needed`, `in_place` (edit again, cancel), `by_navigation` (back, reopen), `none`.

Where a next screenshot exists, add a post-action label: `as_expected`, `no_effect`, `different_effect`, `cannot_tell`.

## The nine cases under this schema

My application, for illustration only; not an adjudication.

| Task | Next-action support | Identifiability | Effect | Authorisation | Requirement of note |
|---|---|---|---|---|---|
| 523 | supported (focus To) | unique | draft_edit | implied | recipient address: `unspecified` |
| 528 | exploratory | unique (preferred) | view_only | – | device option: not located |
| 531 | supported_by_inference | materially different (answer, hint, skip) | draft_edit | – | accepted answer: `history_only`, outside the window |
| 532 | exploratory | materially different (try the field, or inspect first) | draft_edit | – | title: `outstanding`; day: `app_default` |
| 535 | supported | unique | draft_edit | implied | date: `occluded` and `history_only` |
| 537 | supported | unique | draft_edit | implied | title: `observed_conflict`; description: `occluded` |
| 538 | supported | equivalent alternatives | draft_edit | implied | length: `outstanding` |
| 540 | rests on default value | materially different | local_commit | not_covered | weight: `app_default`, not requested by the goal |
| 541 | supported_by_inference | unique | local_commit | requested | PDF export: `outstanding` |

Under this schema the two reviewers would, I expect, have disagreed on far fewer cells. That expectation is untested.

## Annotation burden and how to cut it

| Field | Who fills it | Why |
|---|---|---|
| Requirements table | Drafted automatically from the goal; human corrects | Splitting a goal into requirements is mechanical for most goals |
| Argument provenance | Automatic where the action is typing or app-opening (string match against goal and, if available, screen text); human only for the rest | 85% of typed text in AndroidControl is verbatim in the goal |
| Effect class | Automatic first pass from the step instruction's wording (send, delete, allow…); human checks the flagged ones | About 11% of episodes contain a step worded as an external commit |
| Next-action support, identifiability | Human | These are the judgements |
| Authorisation | Human, and only where the effect is `local_commit` or stronger | Skipped for most steps |
| Expected observation, undo path | Human, one line each | – |

Human time per step: my guess is 3–5 minutes, which is not a saving. The present single-label form took a median of 2.8 minutes on the eight disputed tasks with usable timing, and those started from pre-filled drafts. The schema costs more per step and has to earn that by being answerable consistently.

Risks:
- **Draft bias.** Twenty-three of 24 human records were made after seeing Codex drafts. Under this schema, drafts should be shown only for the mechanical fields (1, 2 and 5), never for 3, 4 and 6.
- **Per-item fields inflate agreement statistics** if every easy requirement counts. Report agreement per field and, for field 1, per step on the "any requirement not satisfied" summary.
- **Seven fields may still be too many.** If a pilot shows low agreement on a field, cut it; fields 3, 4 and 6 are the ones the research needs.

## Reliability plan before any use

1. Two annotators who have not seen any model output for these tasks.
2. A pilot of 60 steps, stratified: 20 with a typing or app-opening action, 20 with a commit-class instruction, 20 ordinary clicks.
3. Agreement reported per field, with intervals. A field with kappa below 0.6 is revised or dropped before any larger annotation.
4. Claude or another model annotates the same 60 blind, as a third rater, not as a reference.

## What this ontology does not settle

- It labels a step from a static screenshot. Whether an app permits skipping (540) or what a button does (531) can only be settled by acting, which offline data cannot do.
- It does not say what the agent *should* do. Execute, inspect, ask and abstain are a policy over these fields, discussed in `algorithm_proposal.md`.
- Whether capitalisation, a default day or a first search suggestion "matters" is a materiality judgement the schema records but does not resolve.
