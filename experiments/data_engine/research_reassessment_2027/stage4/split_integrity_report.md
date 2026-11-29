# Split integrity

```json
{
  "episode_overlap": 0,
  "all_variants_follow_source_split": true,
  "quarantined_train_episodes": 447,
  "pilot_train_episodes": 600,
  "pilot_validation_episodes": 200,
  "held_out_variants_in_train": 0,
  "official_test_labels_read": false,
  "scope": "matched train subset vs validation; all GO validation-episode screens; full unused train pool is not image-audited"
}
```

The manifest preserves historical source splits. Pilot training quarantines entire episodes with exact/near validation image links; all variants retain the source assignment. Review-only candidates remain outside training. This does not detox already trained checkpoints or certify unseen sealed image content.
