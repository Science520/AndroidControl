# Duplicate audit

See [GUIOdyssey audit](gui_odyssey_audit.md) and [quality report](counterfactual_quality_report.md) for scope, thresholds and implications. Machine counts:

```json
{
  "android_control": {
    "train_rows": 4000,
    "validation_rows_checked": 690,
    "exact_cross_split_pairs": 0,
    "near_validation_rows_hamming_le2": 14,
    "quarantined_train_episodes": 27,
    "train_byte_duplicate_excess": 0,
    "validation_byte_duplicate_excess": 1,
    "exact_examples": []
  },
  "gui_odyssey": {
    "train_rows": 4000,
    "validation_rows_checked": 2905,
    "exact_cross_split_pairs": 11,
    "near_validation_rows_hamming_le2": 485,
    "quarantined_train_episodes": 420,
    "train_byte_duplicate_excess": 6,
    "validation_byte_duplicate_excess": 25,
    "exact_examples": [
      {
        "validation": "go:0827765864032601:0",
        "train": "go:5697719904626750:0"
      },
      {
        "validation": "go:3438540165440265:8",
        "train": "go:8634931631749949:7"
      },
      {
        "validation": "go:6708536105158023:3",
        "train": "go:9518595508002998:8"
      },
      {
        "validation": "go:6708536105158023:4",
        "train": "go:9518595508002998:7"
      },
      {
        "validation": "go:6708536105158023:9",
        "train": "go:9518595508002998:7"
      },
      {
        "validation": "go:6708536105158023:10",
        "train": "go:9518595508002998:8"
      },
      {
        "validation": "go:9073820349494464:1",
        "train": "go:6613598365967860:9"
      },
      {
        "validation": "go:9073820349494464:10",
        "train": "go:8416528314742687:2"
      },
      {
        "validation": "go:9338048888396547:0",
        "train": "go:2048595727887096:0"
      },
      {
        "validation": "go:9338048888396547:0",
        "train": "go:2861144179408075:0"
      },
      {
        "validation": "go:9338048888396547:0",
        "train": "go:8946225438988707:0"
      }
    ]
  }
}
```
