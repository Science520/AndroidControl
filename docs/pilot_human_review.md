# Pilot human review protocol

Project 1 is a read-only source for this workflow. Its annotations, all three
native drafts, source records, checkpoint `checkpoint-20261111T145612.571845Z-9c5962`
and existing backups are preserved. Decisions are submitted in separate Label
Studio projects through the existing local service. Nothing starts
`main_annotation`, training, or an approved export.

## 1. Resolve the saved drafts

Comparison project: <http://127.0.0.1:8080/projects/5/data/>.
It contains editable **working copies**, with read-only original geometry,
separate unapproved audit box examples, exact changed fields, complete saved
and draft values, timestamps, source references and the original screenshot.
JSON shows tabs as `\t`; missing values appear as `null`.

| Original task | Working task | Saved / draft difference | Human action |
| --- | --- | --- | --- |
| [4](http://127.0.0.1:8080/projects/5/data?task=34) | 34 | annotation 6 (`status=draft`) / newer native draft 25: adds `notes` | Decide on notes; inspect boxes that include separate three-dot menus. |
| [5](http://127.0.0.1:8080/projects/5/data?task=35) | 35 | annotation 7 / newer native draft 24: adds `notes` | Decide whether to keep or adopt the note. |
| [9](http://127.0.0.1:8080/projects/5/data?task=36) | 36 | annotation 11 has `status=draft`; **no native draft** | Confirm completion; optionally trim A2's trailing tab. |
| [13](http://127.0.0.1:8080/projects/5/data?task=37) | 37 | annotation 15 / newer native draft 44: adds `semantics`, `confidence`, `notes` | Check each assertion before adopting it. |

For each task:

1. Inspect the difference table. Expand “Full original / newest native draft”
   to compare every saved field. The editable section starts from the original
   saved annotation.
2. Select `keep_saved` to preserve every original field exactly, or
   `use_native_draft` after manually copying **all** the draft differences into
   the editable section. This choice never applies changes by itself.
   Select `manual_edit` for partial adoption or any other changes, including
   changing `status` or removing whitespace. Geometry examples are references;
   resize the editable boxes yourself if you adopt them.
3. For a newly entered TextArea such as notes, use Label Studio's **Add** button
   (or Shift+Enter) so it becomes a saved field.
4. Select `I_have_reviewed_and_submit_this_working_copy`, then **Submit**.
   This submits only to Project 5. It does not approve the sample or alter
   Project 1. A retained `status=draft` can be completed later in pilot review.

Do not delete drafts. If you save a new native draft in the working project,
submit that work before advancing; pending working drafts also block advance.

Session:
`state/pilot_reviews/session-20261112T083006.558954Z-b93865`.

## 2. Create the full pilot review after all four submissions

From the repository root:

```sh
.venv/bin/ac-annotate advance-pilot-review \
  --session state/pilot_reviews/session-20261112T083006.558954Z-b93865
```

This verifies all four human submissions, baseline choices, saved draft state
and the unchanged original source. It creates a new immutable checkpoint with
the reconciliation evidence, then calls the existing `make-review-tasks`
workflow in its guarded pilot mode. It returns the new project ID, exact URL,
and task links. Re-running reconciles existing tasks without overwriting them.
The command refuses to create the review project while any decision is missing.

The new project includes **all 20** pilot tasks, including incomplete and
rejected originals, as editable human prefills (native predictions). Original
values and proposed edits remain separate. Its order starts with tasks
4, 7, 11, 13, 14, 19, 1, 6, 5, 9. Each review decision is blank initially;
the audit's Keep/Revise/Reject labels never become review decisions.

| Tasks | Attention required |
| --- | --- |
| 4, 11 | Check box boundaries against secondary controls; example coordinates remain unapproved. |
| 7 | Describe A2/B1/B2 authorship separately: AI drafting, human changes, final human checks, and parent text where known. |
| 13 | Verify the explicitly reconciled semantic checks, confidence and notes. |
| 14 | Resolve A1's ambiguous recipient reference; if adopting the correction, record the actual text origin. |
| 19 | Decide how to record localization correction; retain raw source click `(448,944)`, and do not enlarge the target merely to include it. |
| 1, 6 | Perform missing semantic checks manually; task 6 also lacks confidence. |
| 5, 9 | Verify the final working version and completion status. |
| 2 | Inspect the existing rejection and reasons; make your own review decision. |
| 3, 8, 10, 12, 15, 16, 17, 18, 20 | Audit Keep still requires individual human review. |

For every task, edit the working content as needed, choose the proposal
disposition (`accept`, `modify`, `reject`, or `no_proposal_checked`), write the
reason, select `self_review`, choose a review decision, and explicitly Submit.
Rejecting an edit proposal does not itself reject the sample. `approved` is a
separate human decision; a valid approved sample must also have
`status=submitted` and pass the content checks at export. Unresolved samples
may remain `needs_review` / `needs_context` or be explicitly rejected.

## 3. Freeze the completed human review

After submitting decisions for every review task:

```sh
.venv/bin/ac-annotate finish-pilot-review \
  --session state/pilot_reviews/session-20261112T083006.558954Z-b93865
```

This checks every human decision, reviewer identity, response, and pending
draft, then creates a fresh checkpoint. It does not train or export. New
checkpoints include native original, reconciliation, review and draft snapshots,
the frozen audit proposals, source associations and hashes. Original revisions
remain intact; a changed source or reconciliation blocks reuse of stale proof.

Implementation validation uses only synthetic fixtures in temporary directories;
no real task is auto-submitted, approved or rejected for testing. Read-only
region behavior follows [Label Studio's prediction format](https://labelstud.io/guide/predictions.html),
and comparisons use the native [HyperText tag](https://labelstud.io/tags/hypertext.html).
