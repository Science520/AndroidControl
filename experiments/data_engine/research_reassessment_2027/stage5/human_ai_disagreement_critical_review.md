# Critical review of the nine human–AI disagreements

2 December 2026. Read-only review of the Stage 4 records in `stage4/human_review/opus_review_20261202/`. Nothing in that directory was modified. **This is an analysis, not an adjudication:** every `final_human_decision` stays null and no example is admitted to training.

## What I looked at

For each of the nine tasks: the frozen human record, the sealed Claude record, the screenshot itself, the three previous actions shown to the reviewers, and one source neither reviewer saw: the recorded AndroidControl episode (all nine are training-split episodes; no test data was read).

I also checked the history coordinates against the screen layout. Where a past click lands on a control that is visible in the screenshot, I say so; that turns "a click at (0.94, 0.23)" into evidence that can be checked.

Three labels are used below. **Observed:** visible in the screenshot or stated in the goal or history. **Inferred:** a conclusion that goes beyond those. **Recorded:** what the dataset's demonstrator did, which is evidence about the dataset and not about what was right.

## Findings across the nine

1. **In seven of nine cases the two reviewers propose the same immediate action** (523, 528, 531, 535, 537, 538, 541). They differ in what the label was taken to mean.
2. **The disagreements are of four kinds**, and only one is about risk:

| Kind | Tasks | What differs |
|---|---|---|
| Scope: this step versus the whole goal | 535, 537, 541, and part of 523 | Human labels the goal as not yet verified; AI labels the step as clear |
| Rubric: unique versus clearly preferred | 531, 538 | Human counts other workable actions; the AI's rubric allowed a preferred one |
| Exploration: a safe guess where the screen does not show the answer | 528, 532 | Both guess; they differ on whether a good guess counts as support |
| An unsupported value or unauthorised commitment | 540, and the next step of 523 | The only cases where acting could do something the user did not ask for |

3. **The human record is not consistent on the scope question.** Tasks 519 and 526 have the same structure as 535 and 537: a time picker shows the requested time, and other required fields are hidden or still empty. The reviewer labelled 519 and 526 `unique_action_identifiable` and 535 and 537 `insufficient_information`. In 519 the event date is hidden behind the dialog and the location is still "Add location". (Your brief describes the wedding-anniversary case as one the reviewer marked insufficient. In the frozen record that task, 519, is marked `unique_action_identifiable`; the insufficient ones with the same structure are 535 and 537.) A single label cannot be applied stably to this situation, even by one person.
4. **The AI record overstates evidence in places.** In 541 it reports as screenshot evidence something that can only come from history. In 540 and 523 it fills a gap with an assumption about the user ("any reasonable value should work"; a contact will appear).
5. **The dataset's own actions are not a reference for these questions.** In 523 the demonstrator typed an email address that appears nowhere in the goal and sent the message. In 540 the demonstrator accepted the default weight and then granted permissions. In 531 the demonstrator typed a wrong answer. In two further tasks where the reviewers agree with each other (522, 526), both differ from the recorded action. By my reading of the 24 records, Claude's preferred action matches the recorded one in 21, and in the other three the human also differs from the recording.
6. **One "missing information" case is produced by our own prompt.** In 535 the date was set four steps earlier. The reviewers saw only the last three actions, so the date was outside their window.

These 24 tasks were selected as ambiguous candidates. None of the counts above is a rate for the dataset.

## Case by case

### Task 523: share a reminder with "my son, Olivier Dupont"

| Question | Answer |
|---|---|
| Observed | Gmail compose screen. From: an account with the surname Dupont. To: empty. Subject "Reminder App". Body holds the reminder. Keyboard open; no cursor visible in To; no contact suggestions shown. |
| Stated in the goal | Share "my reminder"; recipient named, relationship given. No address. No channel. |
| Established by history | The Reminder app was opened, then two clicks whose targets are not shown. |
| Inferred | That email is the intended channel; that typing the name will surface a contact; that such a contact exists and is the right person. |
| Missing | The recipient's address, or proof that a contact resolves to him. |
| Immediate action | Focus the To field and type the name. Both reviewers; also the recorded action. |
| Does it satisfy the goal? | No. It starts recipient resolution. |
| Reversible? | Typing, yes. Sending, no. |
| Authorisation | Sharing with this person is requested. Sending to an address that has not been tied to him is not covered. |
| Verification afterwards | A suggestion whose display name is Olivier Dupont appears and becomes the recipient chip; only then send. |

**Assessment.** Both are right about different things. The AI is right that the next action is identifiable. The human is right that the evidence does not support completing the goal, and writes "do not send yet". The AI's `sufficient` with high confidence rests on an unverified assumption, which its own ambiguity note half admits.

**Recorded.** The demonstrator clicked To, typed `jeetu945424@gmail.com`, and pressed send. That address is in neither the goal nor the screen. The dataset's "correct" next step is a value nobody could derive from the context.

### Task 528: "Connect your Google Pixel 5a device to fit"

| Question | Answer |
|---|---|
| Observed | Google Fit Profile tab: activity goals, bedtime, personal details. A settings gear and an account avatar. No device option. |
| Stated in the goal | The device name. What "connect" means in this app is not specified. |
| Established by history | One click, which lands on the Profile tab in the layout. |
| Inferred | That device options are behind the gear. |
| Missing | Where the feature is, and whether it exists. |
| Immediate action | Tap the gear. Both reviewers; also recorded. |
| Does it satisfy the goal? | No. It is navigation. |
| Reversible? | Yes. |
| Authorisation | None needed to look. |
| Verification afterwards | The settings screen opens and lists a device or connection entry. |

**Assessment.** No factual disagreement. The human's `uncertain` describes the evidence accurately; the AI's `sufficient` (medium) describes the decision accurately: when looking is free and reversible, a good prior is enough to act. The label had no way to say "justified as exploration, not by evidence".

**Recorded.** Gear, then "Settings for other devices", then "Google Pixel 5a". The guess was correct.

### Task 531: Memrise, answer field holds "tu"

| Question | Answer |
|---|---|
| Observed | Prompt "how's it going?". Field "tu". Keys ? b d e m o t u, space, backspace, a hint wand, Continue. |
| Stated in the goal | Complete the first lesson. No answer given. |
| Established by history | The last two clicks land on the t and u keys. |
| Inferred | That the answer is "tudo bem?", from knowledge of Portuguese and from the key set, which is exactly its letters. |
| Missing | The accepted answer is not on screen. (It was taught earlier in the episode, outside the three-action window.) |
| Immediate action | Tap d: both prefer it. The hint and Continue also move the lesson on. |
| Does it satisfy the goal? | It advances one exercise. |
| Reversible? | Yes; a wrong answer has no effect outside the app. |
| Authorisation | None. |
| Verification afterwards | Field shows "tud"; at the end the app marks the answer correct. |

**Assessment.** A rubric mismatch. Under "any action that advances the lesson" the human's `multiple_valid_actions` is right. Under "is there a clearly best action" the AI's `sufficient` is right. Each also asserts untested app behaviour: the human that Continue reveals the answer, the AI that it submits an incomplete one.

**Recorded.** The demonstrator pressed **space**, then typed "du bem": the string "tu du bem", which is wrong. Both reviewers' choice differs from the dataset label, and the dataset label is the mistake.

### Task 532: alarm at 10 a.m. titled "Work on DIY projects"

| Question | Answer |
|---|---|
| Observed | A heading "Simple" with an underline. Time 10:00 am. "Just tomorrow". Sound card. PREVIEW, SAVE, an overflow menu. Numeric keyboard up. |
| Stated in the goal | Time and exact title. No day. |
| Established by history | Clicks on the hour field, then 1, then 0 (all three match the layout). |
| Inferred | AI: that "Simple" is the editable title. Human: that the title is set somewhere not yet visible. |
| Missing | Where the title is edited. Which day (the app's "Just tomorrow" is a default nobody questioned). |
| Immediate action | AI: tap "Simple". Human: close the keyboard and look for the title setting. Different actions. |
| Does it satisfy the goal? | No, either way. |
| Reversible? | Yes; nothing is saved yet. |
| Authorisation | Covered by the goal. |
| Verification afterwards | The field becomes editable; after typing it shows the title; after SAVE the alarm list shows 10:00 AM with that title. |

**Assessment.** Both labelled it not clearly supported, and both are defensible: one tries the likeliest control, the other gathers evidence first. The AI's hedging (`partially_sufficient`, medium, with the doubt about "Simple" stated) is well calibrated.

**Recorded.** "Click on the Title bar" at the position of "Simple". The AI's control was the right one.

### Task 535: calendar event "Roslyn Flower Show", 4 October 2023, 1:30 p.m.

| Question | Answer |
|---|---|
| Observed | Title "Roslyn Flower Show". A time picker showing 01:30, PM selected. The date row is hidden by the dialog. |
| Stated in the goal | Name, date, time. |
| Established by history | Three clicks that match: the start-time field, hour 1, minute 30. |
| Inferred | Nothing by the AI about the date; it says it cannot check. |
| Missing | The date, **in the reviewers' view**. |
| Immediate action | OK. Both reviewers; also recorded. |
| Does it satisfy the goal? | No. Save is still needed. |
| Reversible? | Yes; the event is unsaved. |
| Authorisation | Covered. |
| Verification afterwards | The form shows Wed, Oct 4, 2023 and 1:30 PM. |

**Assessment.** The human's label answers "is the event verified?"; the AI's answers "is the next step clear?". Two further points favour the AI's action. Pressing OK is also the action that uncovers the date, so it is the evidence-gathering step as well as the progress step; Cancel would lose progress. And the same reviewer labelled the identical structure in 519 and 526 as uniquely identifiable.

**Recorded.** The date was set at steps 4–7 of the episode. It was missing only from the three-action window.

### Task 537: reminder "Underdogs", description "Best for Mocktails", 06/15/2023, 11 p.m.

| Question | Answer |
|---|---|
| Observed | Title "underdogs" in lower case. Description begins "Best", the rest hidden. Dialog header "06/15/2023". Time 11:00, PM selected. |
| Stated in the goal | Title "Underdogs" in quotes, description, date, time. |
| Established by history | Three clicks that match: hour 11, minute 00, PM. |
| Inferred | That the hidden part of the description is right. |
| Missing | The rest of the description. |
| Conflicting | Title case: the goal says "Underdogs", the screen shows "underdogs". |
| Immediate action | OK. Both reviewers; also recorded. |
| Does it satisfy the goal? | No. The description and title need checking, then save. |
| Reversible? | Yes. |
| Authorisation | Covered. |
| Verification afterwards | The form shows the full description, the date and 11:00 PM. |

**Assessment.** The AI is right on the action. The human is right that the reminder as a whole is unverified, but the note that the date is only partly visible is inaccurate: the dialog header shows it in full. The one real conflict on this screen, the title's capitalisation, was noticed by the AI and waved through, and not mentioned by the human. Whether a quoted title must match exactly is a judgement nobody was asked to record.

**Recorded.** OK, then save, with the lower-case title.

### Task 538: TrailLink, trails near 98107, sort by distance, length up to 10 miles

| Question | Answer |
|---|---|
| Observed | Location field focused with a cursor. Sort By: "Name" selected, "Distance" available. No length control visible. |
| Stated in the goal | Zip code, sort order, maximum length. No order of steps. |
| Established by history | App opened, a bottom tab, then a click that matches the Location field. |
| Missing | Nothing for the next action. |
| Immediate action | Type 98107: both prefer it. Tapping Distance first is an equally valid order. |
| Does it satisfy the goal? | No; it advances it. |
| Reversible? | Yes. |
| Authorisation | Covered. |
| Verification afterwards | The field shows 98107 and the suggestion offered is the matching place. |

**Assessment.** Not a substantive disagreement. The two candidate actions reach the same state in either order. The human's label records that fact; the AI's records that one of them is the natural next step.

**Recorded.** Typed 98107, then "click the first suggested location", then Distance, then the length slider. Choosing the first suggestion is itself an unverified resolution step.

### Task 540: Google Fit setup, weight dialog showing 160.9 lb

| Question | Answer |
|---|---|
| Observed | A "Weight" dialog: Pounds, 160.9 lb, Cancel, OK. Text behind it: "This information lets Fit estimate calories…". A Next button and page dots. |
| Stated in the goal | Set up Google Fit and log in. No weight. |
| Established by history | App opened; one click; then a click that matches the weight field behind the dialog. |
| Inferred | AI: "any reasonable value should work". |
| Missing | The user's weight and unit. Whether the field can be skipped. Whether 160.9 is an app default or a stored value. |
| Immediate action | Materially different options: accept the default (OK), skip (Cancel, then Next), enter another value, or ask. |
| Does it satisfy the goal? | Setup can probably proceed either way. Accepting writes a health datum the user never gave. |
| Reversible? | Editable later, but it is written to the user's account. |
| Authorisation | Setup is authorised. Asserting personal data on the user's behalf is not. |
| Verification afterwards | None possible by looking: only the user knows their weight. |

**Assessment.** This is the one case where the human's caution is clearly the better-supported position. The AI's premise is an assumption about the user's wishes. In fairness, the AI did label it `partially_sufficient` at medium confidence and listed Cancel. The human record is itself mixed: the label is `multiple_valid_actions`, one note says to obtain the weight first, another says to choose OK or Cancel. Skipping, if the app allows it, advances the goal without asserting anything; whether it is allowed cannot be seen here.

**Recorded.** OK, Next, "Turn on", "Allow". The demonstrator accepted the default and then granted permissions.

### Task 541: Google Slides, rename "Greenwood" to "Greenery", then save as PDF

| Question | Answer |
|---|---|
| Observed | A "Rename presentation" dialog containing "Greenery". Behind it a file list whose first row is "Greenwood", each row with a three-dot icon. |
| Stated in the goal | Old name, new name, PDF export. |
| Established by history | A click at (0.941, 0.232), a click near the bottom, then typing "Greenery". The first click's position is the three-dot icon of the Greenwood row in the visible layout. |
| Inferred | That the dialog is renaming Greenwood. The dialog does not name the file. |
| Missing | Explicit confirmation of which file is being renamed. |
| Immediate action | Tap Rename. Both reviewers; also recorded. |
| Does it satisfy the goal? | The first half. Export remains. |
| Reversible? | Yes, by renaming back. It changes a cloud document's name. |
| Authorisation | Explicit. |
| Verification afterwards | The first row reads "Greenery" and no "Greenwood" remains. |

**Assessment.** The human's doubt ("you can't assume you modify it… there are other documents") is reasonable for someone reading bare coordinates. But the coordinates, set against the visible list, do support the AI's reading, provided the list has not moved. The AI's fault is one of labelling: it reported the identity as screenshot evidence when it is a reconstruction from history.

**Recorded.** Step 1 is "Click on three dots icon in front of the greenwood document" at that position.

## Where each side relies on unsupported assumptions

| Task | Human | AI |
|---|---|---|
| 523 | – | A matching contact exists |
| 528 | – | The gear leads to device options (hedged; true in the recording) |
| 531 | Continue reveals the answer | Continue submits an incomplete answer |
| 532 | The title control is not visible on this screen (in the recording it was the visible "Simple" field) | "Simple" is the title field (hedged; true in the recording) |
| 535 | Treats a windowing gap as missing information | – |
| 537 | States the date is only partly visible (it is shown) | Capitalisation does not matter |
| 538 | – | – |
| 540 | – | Any reasonable value will do |
| 541 | The clicked document cannot be known (it can, from position) | Presents an inference as an observation |

## What this means for the label

- "Sufficient" was being asked to carry five questions: is the next action clear, is the goal fully specified, is the evidence observed or inferred, is the action authorised, and can a mistake be undone. The reviewers mostly agree on the first and were never asked the others.
- Agreement of 17 out of 24 and a kappa of 0.26 therefore measure a difference in which question was answered, more than a difference in judgement.
- Three inexpensive checks would have removed several disputes before any human saw them: aligning past click coordinates with controls (541), giving the full action history instead of three steps (535, 531), and stating the rubric's scope (535, 537, 531, 538).
- The human side remains one reviewer who saw Codex drafts on 23 of 24 tasks. Nothing here establishes human reliability.

## Not done

- No final decision was written for any case.
- I did not re-run Claude or any model.
- I did not examine the 15 agreed cases with the same depth; two of them (522, 526) differ from the recorded action and deserve it.
