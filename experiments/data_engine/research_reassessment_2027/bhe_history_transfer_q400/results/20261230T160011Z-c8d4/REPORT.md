# Does the effect survive replacing historical tap coordinates with target names?

**This study did not establish that Sham loses agreement or that BHE attenuates such a loss.** On 41 eligible episodes, naming taps changed Sham agreement by −1.52 percentage points and BHE agreement by +0.61. The difference in changes was +2.13 points (unadjusted 95% paired CI −1.21 to +5.48, Holm p = .351). The data remain compatible with effects in either direction. No verified historical outcomes were available, so the placement of observed outcomes remains untested.

[Protocol](../../protocol.md) · [Dated freeze](freeze.json) · [Provenance and exclusions](PROVENANCE.md) · [Runtime](RUNTIME.md) · [ACL text](ACL.md) · [Verification](../../README.md)

## What changed

For replay (R), each prior action was complete compact JSON. For named taps (N), the prior coordinates gave way to the operation and a bracketed, unique label from the pre-tap accessibility tree. All non-taps, numbering, goals, screens, visual tokens and response schemas stayed fixed. These formats reconstruct features of [AndroidControl Appendix C](https://www.proceedings.com/content/079/079017-2925open.pdf) and the [Mobile-Agent history builder](https://github.com/X-PLUG/MobileAgent/blob/89f32f36745ec3cb2d5b9ad85d617060d4343c41/Mobile-Agent-v3.5/android_world_v3.5/android_world/agents/mobile_agent_v3_agent.py#L267-L281). See the [redacted examples and differences](../../sources.md).

The CPU audit verified 94 of 470 tap names individually. Requiring names for every tap left 41 of 400 screens, containing 44 taps. All 41 were paired within every seed. The release schema and local records supplied zero verified historical outcomes. Accordingly the outcome templates O and NO were ineligible. The name-only branch was fixed before inference. The synthetic fallback was never triggered.

## Agreement with the recorded next action

Each cell has 328 replies from the same 41 episodes across eight seeds. The pooled proportions are descriptive. Y measures a strict full-action match and A measures an operation match. A valid JSON reply can disagree with the reference.

| Training | History | Y | A | Invalid | Missing | Surplus | Filtered Y |
|---|---|---:|---:|---:|---:|---:|---:|
| Sham | R | 197 (60.06%) | 259 (78.96%) | 0 (0%) | 0 (0%) | 0 (0%) | 197 (60.06%) |
| Sham | N | 192 (58.54%) | 255 (77.74%) | 0 (0%) | 0 (0%) | 0 (0%) | 192 (58.54%) |
| BHE | R | 196 (59.76%) | 259 (78.96%) | 0 (0%) | 0 (0%) | 0 (0%) | 196 (59.76%) |
| BHE | N | 198 (60.37%) | 259 (78.96%) | 0 (0%) | 0 (0%) | 0 (0%) | 198 (60.37%) |

All 1,312 production replies were valid and terminated within the cap. There were 529 valid disagreements. No output was repaired, dropped or rerolled. Filtering surplus fields therefore left Y unchanged. Across paired seed–episode decisions, Sham gained 28 matches and lost 33 moving to N. BHE gained 29 and lost 27. The net changes conceal switches in both directions.

[Cell counts and rates](aggregate.csv) · [All seed counts and rates](per_seed.csv) · [Error inventory](errors.csv) · [Scoring seal](scoring.json)

## Paired changes in percentage points

For each seed, d is Y under N minus Y under R. D subtracts the Sham change from the BHE change. It also equals the change in the BHE minus Sham gap. Six of eight seeds had positive D. Sham itself declined in three seeds, improved in four and tied in one.

| Contrast | Estimate | 95% paired t CI | Crossed 95% interval | t(7) | Raw p | Holm p |
|---|---:|---:|---:|---:|---:|---:|
| Sham change | −1.52 | [−7.78, +4.73] | [−12.20, +9.15] | −0.576 | .5825 | .5825 |
| BHE change | +0.61 | [−4.36, +5.57] | [−9.15, +10.37] | — | — | — |
| Difference D | +2.13 | [−1.21, +5.48] | [−3.66, +7.93] | 1.507 | .1755 | .3510 |
| BHE − Sham under R | −0.30 | [−2.60, +1.99] | [−4.88, +4.88] | — | — | — |
| BHE − Sham under N | +1.83 | [−0.28, +3.94] | [−1.52, +5.49] | — | — | — |

Two-sided tests use eight paired seed differences, with Holm correction over the two prespecified tests. The t intervals are unadjusted. Sensitivity intervals use 10,000 crossed bootstrap draws resampling seeds and episodes independently, with the same weights in all four cells. They widen substantially when episode variation is included.

![Individual seed differences and paired t intervals for the five contrasts](effects.png)

[Vector plot](effects.pdf) · [Estimates](estimates.csv) · [Seed differences and switches](paired_seeds.csv)

| Seed | Sham change | BHE change | D | BHE − Sham R | BHE − Sham N |
|---|---:|---:|---:|---:|---:|
| 5116 | −3 | −2 | +1 | 0 | +1 |
| 5117 | +1 | +2 | +1 | +1 | +2 |
| 5118 | 0 | +2 | +2 | −2 | 0 |
| 5119 | +2 | +4 | +2 | −1 | +1 |
| 5120 | −6 | −3 | +3 | −1 | +2 |
| 5121 | +1 | 0 | −1 | +1 | 0 |
| 5122 | +3 | +1 | −2 | +1 | −1 |
| 5123 | −3 | −2 | +1 | 0 | +1 |

The seed table gives differences in match counts per 41 episodes. One match equals 2.44 percentage points. The companion CSV also supplies each difference in points.

## Implications for review

Evidence for transfer remains inconclusive. A positive point estimate for D cannot establish attenuation when the baseline loss itself is uncertain. The absence of invalid answers also leaves little scope here for improvements in syntax. Failure to reject the two nulls does not establish equivalence.

This previously analyzed panel is exploratory. The strict name rule selected 10.25% of it, predominantly screens with one past tap. Step and screenshot hashes verify the pre-tap association, but independent AX timestamps are unavailable. Names introduce semantic content, remove spatial information and shorten inputs by 16.10 tokens on average. Their effects cannot be attributed solely to formatting or copying. These reconstructions cannot estimate interface prevalence or certify third-party behavior. No inference about outcome placement follows from this subset.
