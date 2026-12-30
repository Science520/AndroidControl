# Q400 eligibility and provenance

The [source notes](../../sources.md) specify the external references, input examples, alignment, timestamps, and exact selection rules. The model-blind [decision](../../protocol.md) was [frozen](freeze.json) at 16:06:16 UTC on 30 December 2026. All following values are from CPU checks completed before that freeze.

The 400 unique episodes contain 813 prior actions, including 466 clicks and four long presses. Converted train commands agree exactly for all 813. All 470 pre-tap screen and forest pairs passed step and hash alignment. No independent capture timestamps exist. There were no observed execution outcomes. No action-specific target names were recorded in the tap commands. The name analysis therefore uses pre-tap accessibility labels.

| Eligibility decision | Taps | Screens by first failure |
|---|---:|---:|
| No prior tap | — | 97 |
| No unique containing window | 12 | 5 |
| No actionable node | 19 | 15 |
| Multiple actionable nodes | 130 | 88 |
| No label on that node | 156 | 105 |
| Conflicting text and description | 11 | 5 |
| Unsafe or unclear label | 13 | 12 |
| Duplicate visible label | 35 | 32 |
| Passed | 94 | 41 |
| Total | 470 | 400 |

The screen column attributes a failure to the earliest unresolved tap. [Cases](cases.json) lists each reason, including subsequent failures. Of 303 screens with taps, 41 passed every check (13.53%, 10.25% of Q400). These contain 43 clicks and one long press. Thirty-eight have one tap, three have two and none have three. Fifty other individually verified taps occur on excluded screens. No difficult case was dropped after eligibility was frozen.

## Token and identity checks

The [per-screen file](lengths.csv) includes all 400 cases. Counts use the original tokenizer on the unpadded prompt, including visual tokens. For the same 41 screens under both templates the values are as follows.

| Input | Mean tokens | Range | Mean change from Q4 | Mean change from Q7 |
|---|---:|---:|---:|---:|
| Q4, operation only | 628.54 | 610–652 | 0 | −30.49 |
| Q7, inline status | 659.02 | 632–706 | +30.49 | 0 |
| R, complete | 651.34 | 628–695 | +22.80 | −7.68 |
| N, named | 635.24 | 610–663 | +6.71 | −23.78 |

N minus R averages −16.10 tokens (range −38 to +4). All Q4 and Q7 prompts round-tripped exactly. R matches Q7 with the synthetic status removed. Every non-tap, index, goal, non-history segment, system schema, reply key, grid, visual token position, PNG and cached pixel hash matched. No prompt plus its 96-token generation allowance exceeded 2,048. Zero unmatched or silently truncated cases. Missing N lengths indicate a CPU exclusion. See [matching](matching.json), [coverage](coverage.json), [audit](audit.json) and [adapter lineage](adapters.json).
