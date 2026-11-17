# Prospective protocol release — HOLD / NOT RELEASED

Observed: annotation QA failed before any new predictions. This is not a Qwen accuracy failure: the model was not evaluated. protocol_hold_manifest.json pins the exact copied protocol, amendment, prompt, V2 parser, processor configuration, model revision and recorded weight hashes. No release manifest asserting success is issued.

Unchanged preregistered gates: at least 18 valid approvals, 8 episodes, 7 packages, no episode above 3 examples, at least two human contrast categories with at least two examples each; no unresolved visual identity or provenance violations; strict output validity 100%; exact visual-target hit rate >=85%; episode-macro exact accuracy >=80%. Functional scoring separately requires >=10 complete verified-region examples across >=5 episodes, >=90% verified functional-region hits and 100% validity. Zero supplied functional evidence means functional results N/A, never success.

Output validity remains the exact frozen V2 schema/fence/range contract. Coordinates remain continuous original-image pixels after independent x/y scaling, scored with half-open rectangles and no dilation/clamping. Partial functional regions supply supported hits and unknown outside outcomes; complete-region hit rate is distinct from executed action success. Invalid responses count as misses in fixed eligible denominators. None of these rules changes because of the current annotation problems.

The UI v1.1 amendment is already frozen and does not relax functional-evidence semantics. If the user authorizes explicit multiple-submission reconciliation, record a new annotation adapter version with source IDs/hashes and human selection; preserve all originals. Do not silently pick the latest Task 68 record or change partial to not_assessed.

Even after a later successful development validation, STOP for explicit user release approval before touching the sealed pilot. No new model comparisons or training are authorized by a statistical pass alone.
