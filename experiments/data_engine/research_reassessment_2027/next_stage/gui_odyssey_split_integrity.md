# GUIOdyssey split integrity

27 November 2026. Numbers: `second_dataset/gui_odyssey/audit/split_integrity.json`. Scripts: `scripts/eligibility.py`, `scripts/build_dev_split.py`.

## Official splits

Four official splits, each train/test only. **There is no official validation split.**

| Split | Train episodes | Test episodes | Test is |
|---|---|---|---|
| random | 6,668 | 1,666 | random 20% |
| task | 7,199 | 1,135 | held-out task templates |
| device | 6,953 | 1,381 | the tablet |
| app | 7,165 | 1,169 | held-out apps |

The four test sets overlap only partly, so an episode in one split's training set can be in another's test set.

## What is sealed

**Every episode that is in the test set of any official split is sealed: 4,232 episodes (65,814 steps).** Only their ids, and the public index row needed to count them, were read. Their annotation files were never kept on disk. Their screenshots are inside the downloaded archives, because the archives are not split by episode, but are not extracted.

**Eligible: 4,102 episodes (62,079 steps) that are in the training set of all four official splits.** Eligible and sealed do not intersect. The official split files are stored unchanged.

This is stricter than using one official split, and it costs half the data. It keeps all four official tests usable later, including the three out-of-distribution ones.

## Development split (ours, inside the eligible pool)

Because there is no validation split, I built one. It is version `dev-v1`, fixed by hash order with no dependence on any result.

| | Episodes | Steps |
|---|---|---|
| Development | 200 (stratified by device × category) | 2,905; 1,000 scored (5 hash-chosen steps per episode) |
| Training pool | 3,901 | 59,163 |
| Removed from the pool | 1 (same goal text as a development episode) | |
| Training subset for matched runs | 2,461 | 4,000 (seeded sample, same size as for AndroidControl) |

Checks:

| Check | Result |
|---|---|
| Episodes shared between training subset and development | 0 |
| Goal texts shared | 0 |
| Screenshot files shared | 0 |
| Sealed ids in either set | 0 |
| Rebuilding the split gives the identical file | yes |

## What this split is and is not

- It is **in-distribution**: all 58 task templates and all 100 apps of the development episodes also occur in the training pool. It tests the same thing as the official random split, not generalisation to new apps, tasks or devices.
- The tablet does not appear at all in the eligible pool, since every tablet episode is in the official device test set.
- Three goal texts are shared between an eligible and a sealed episode. That does not affect the development split, but would matter if the sealed sets were later used: those three eligible episodes would have to be dropped from training first.
- Scored development steps: click 638, type 114, home 93, complete 74, scroll 70, incomplete 6, recent_apps 5. `back` and `long_press` do not occur among them, so nothing can be said about those two actions on this dataset.
