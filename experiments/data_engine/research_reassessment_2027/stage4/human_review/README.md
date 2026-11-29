# Independent Stage 4 review package — not uploaded

The prepared source candidates in tasks.json are an **adjudication-side manifest**, not the blind upload payload: they retain original actions and previous annotation evidence for provenance. Do not upload that file directly. label_config.xml and masked_tasks.json are the intended first-round form/payload. An upload script is deliberately absent.

First-round reviewers see only the screenshot, episode goal and observed previous actions, and independently identify possible next actions. They must not see the original step instruction, target action, old boxes, partner action, or model outputs. Use two independent reviewers. Do not put the masked and unmasked versions in one visible task list for the same reviewer before submission.

After those answers are locked, adjudicators may read tasks.json to judge the alternative instruction's visibility, executability and goal consistency, keeping valid alternatives and unknown cases. No relation is auto-approved from an old localization label. Existing Project 9/12/13 content is not modified. A new independent project requires the user's explicit upload approval.

At least one of the two saved Project 12 examples may support a valid alternative ordering rather than an error. Treat it as a control unless the observed task prefix proves otherwise. All candidates remain review_only, separate from pilot training. The source episode is held out from the earlier 4,000-example training subset by its existing review reservation.
