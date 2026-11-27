# Episode-level analysis

137 validation episodes, 1 to 24 steps each (median 4). Per-step scores are averaged over the three seeds, then averaged within the episode. Full numbers, including every episode's value: `cross_condition_results.json` (`episode_level`). Figure: `cross_condition_visualizations/6_per_episode_change.png`.

## Per-episode change

| Contrast (same checkpoint) | Median episode | 10th–90th percentile | Episodes with no loss | Episodes losing more than half |
|---|---|---|---|---|
| C: instruction removed | −80 | −48 to −100 | 0.7% | 81.0% |
| C: instruction replaced by goal + history | −50 | −3 to −82 | 10.2% | 43.8% |
| B: goal and history removed | −40 | −8 to −73 | 6.6% | 24.8% |
| B: history removed (`none`) | −11 | 0 to −50 | 38.7% | 8.8% |

Losing the step instruction hurts essentially every episode. Losing history hurts a minority of episodes, and those heavily.

## Do episodes differ more than chance?

Test: shuffle the step-level changes across episodes, keeping episode sizes, and compare the spread of episode means with the observed spread (2,000 shuffles).

| Contrast | Observed SD of episode means | Expected under shuffling | p |
|---|---|---|---|
| C: instruction removed | 24.2 | 24.9 | 0.58 |
| C: instruction replaced by goal + history | 28.1 | 29.3 | 0.72 |
| C: goal + history gain over no instruction | 24.0 | 22.8 | 0.19 |
| B: goal and history removed | 28.8 | 26.8 | 0.11 |
| B: history removed | 22.1 | 24.0 | 0.89 |

**No evidence that the effects vary by episode beyond what the mix of steps inside each episode explains.** The variation is at the step level (action type, position), not the task level. With 137 episodes this test would miss a modest episode effect.

## Position in the episode

| | First step | Steps 1–2 | Steps 3–5 | Steps 6+ |
|---|---|---|---|---|
| C: loss when the instruction is removed | 89.5 | 71.2 | 74.0 | 63.1 |
| C: gain from goal + history over no instruction | 41.4 (33 to 49) | 25.6 (20 to 31) | 20.9 (15 to 27) | 5.3 (1 to 10) |
| B: loss when goal and history are removed | 49.4 | 33.2 | 39.3 | 17.8 |
| B: loss when history is removed (`none`) | 0.0 | 21.8 | 34.2 | 43.3 |

- **The goal is a good substitute for the step instruction early in a task and a poor one late.** The first step is usually "open the app the goal names". By step six the goal no longer says what to do next, and the gain from goal + history is 5 points.
- The loss from removing history grows with position, as it must: later steps have more history to lose. On first steps the `none` prompt is identical to the native one, so the change is exactly zero, which doubles as a determinism check.

By episode length the same pattern appears (gain from goal + history: 30.7 in episodes of 2–4 steps, 28.5 in 5–6, 16.6 in 7 or more).

## Applications

The data has no application field. An application can be inferred only for the 45 episodes that contain an open_app step, and those name 41 different apps, so there is at most one or two episodes per app. **A by-application analysis is not possible with this validation set.** Episodes with and without an open_app step do not differ reliably (substitution gain 27.2 versus 21.5, intervals overlap).

## Seed stability

Every primary and substitution contrast has the same sign in all three seeds, and seed-to-seed spread is smaller than the episode interval:

| Contrast | Seed 1 | Seed 2 | Seed 3 | Episode interval half-width |
|---|---|---|---|---|
| C: native − instruction removed | 74.3 | 75.4 | 72.9 | 3.7 |
| C: native − goal + history | 49.3 | 52.2 | 49.6 | 4.8 |
| B: native − goal and history removed | 38.3 | 35.1 | 33.0 | 4.2 |
| B: native − history removed (`none`) | 24.1 | 26.1 | 24.1 | 5.0 |
| A: native − wrong screenshot | 25.1 | 24.5 | 25.7 | 3.5 |

The out-of-distribution cells vary more between seeds than anything else: A given a step instruction scores 76.8, 77.7 and 70.9; B given one scores 78.1, 71.9 and 76.2. Behaviour on inputs a model was not trained on is less tightly determined by training, which is itself worth knowing.
