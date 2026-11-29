# Context-adaptive policy learning: conditional proposal

29 November 2026. Internal design review: **hold for semantic and sufficiency labels**. No training launch.

Let x=(S,G,H,I,m), with field availability m. Reliability r_j, remaining-context sufficiency q and visual feasibility v are distinct. Source-correct text can be insufficient; disagreeing fields may each describe valid actions. Availability is observed; reliability and recoverability must be predicted without source targets or corruption metadata at inference.

The main experiment treats the episode goal as a protected task constraint, history as an observed trace and step instructions as fallible suggestions. Wrong-goal cases are diagnostic unless an independent trusted task record exposes the corruption. A corrupted goal and a legitimate new request can otherwise create identical observed inputs with different desired actions. No policy can infer the hidden original intent from that input alone. Do not supervise blind loyalty to the hidden source goal.

## Minimal objective

For a reviewed group, x+ is a sufficient reference, x− a misleading variant, a* a justified fallback and a− an executable alternative. q=1 only when blinded reviewers identify a* from remaining context and exclude a− under the protected task. Unknown labels receive zero weight. A sensitivity pair (u,a_u),(v,a_v) represents two legitimate intents with distinct verified actions.

    L = Lnative + λrec E[q (−log πθ(a*|x−))]
        + λpair E[q KL(stopgrad πθ(.|x+) || πθ(.|x−))]
        + λrank E[q max(0, δ − log πθ(a*|x−) + log πθ(a−|x−))]
        + λsens [−log πθ(a_u|u) − log πθ(a_v|v)]
        + λrel Σj wj CE(rθ,j(x),rj) + λsuf wq CE(qθ(x),q).

KL uses teacher-forced token distributions on the same verified action prefix, not unrelated output sequences. The sufficient reference is detached; native CE prevents arbitrary self-consistent wrong policies. Ranking uses length-normalized action log likelihood, with a normalization sensitivity check. Freeze action schema/tokenization across baselines.

Start with **Lnative + Lrec + Lpair + Lsens**, without heads, gate or ranking. KL and distillation are established; the candidate contribution is sufficiency-conditioned invariance together with legitimate-change sensitivity. Compare to the same data under ordinary action CE. If that comparison fails, drop the method claim.

For q=0 or unknown, do not label a* as recoverable. Use clarification/termination only when independently justified. Wait remains an environment action. A later structured decision field (act / clarify / terminate) must be introduced to all compared methods, not silently added to existing checkpoints.

## Supervision

Demonstrations supply original actions. Transformations supply availability/provenance labels only. Two reviewers independently see the remaining-view input, blind to model predictions and target action, and identify possible actions, ambiguity, alternative feasibility and goal consistency. Subsequent adjudication compares answers with the source. Keep unknown/disagreement explicit and report coverage/agreement by category. Visual rectangles do not establish executable regions. No target boxes, future actions or corruption metadata enter model inputs.

Both pair members remain in one episode-safe split. Balance corrupted sources where a trusted anchor exists; use legitimate-change positives against shortcuts such as always trusting G or ignoring I. Dataset memberships and audit flags are evaluator-only. Model-input JSONL is separate from target-bearing records.

## Complexity

Ordinary SFT costs approximately C per exposure; paired training costs up to about 2C per group, depending on reference caching/detach. Match actual image exposures, supervised/nonpadding tokens and measured GPU-time, as well as updates. A training-only consistency loss adds no inference pass. Auxiliary heads cost O(d), but a real masking gate needs another prefill or architectural modification; do not advertise a one-pass gate without implementing it. Start without a gate.

## Ablations, sensitivity, generalization

Compare ordinary SFT, independent dropout, structured dropout, identical-data recovery SFT, termination SFT and ConflictGuard-style inference. Remove pair loss, sufficiency conditioning and sensitivity positives separately; compare shuffled versus oracle sufficiency labels. Include always-ignore-I and simple contradiction controls. Fix λrec=1; first compare λpair=0 and 0.3. Later train-only calibration may use {0.1,0.3,1}, λsens {0.3,1}, δ {0,0.5,1}; no full Cartesian sweep without a new budget.

Hold out corruption templates, lexical substitutions, absence markers, apps/task templates and authority patterns; test second-dataset transfer and valid instruction changes. Freeze thresholds before three-seed confirmation. Measure recovery, native accuracy, legitimate-change responsiveness, false refusal/wait, worst strata, calibration and actual latency.

## Abandon criteria

Abandon if reviewers cannot identify sufficient fallback context; useful supply collapses after duplicate quarantine; gains vanish against identical-data recovery SFT; native or valid-change performance loses more than 2 points without a justified tradeoff; gains rely on synthetic markers, one seed or known templates; independent-dataset replication fails; or overhead exceeds an equally effective simpler baseline. Tight intervals excluding a 3-point recovery benefit reject practical value under the pilot target. Wide intervals mean inconclusive, not equivalent.
