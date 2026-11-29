# Independent redundancy audit

No checkpoint output was used to fit these metrics. History-only TF–IDF/logistic models use prior action types, grouped out-of-fold training predictions and untouched validation episodes. Neither action-type prediction nor lexical overlap establishes functional sufficiency.

```json
{
  "android_control": {
    "train_rows_after_quarantine": 3961,
    "train_episodes": 3270,
    "lexical_train_median": 0.09523809523809523,
    "history_oof_accuracy": 0.6541277455188084,
    "history_oof_balanced_accuracy": 0.17927985198048457,
    "history_validation_accuracy": 0.6275362318840579,
    "majority_validation_accuracy": 0.6086956521739131,
    "model": "sklearn TFIDF word 1-2grams + LogisticRegression C1; history action types only; no target arguments in features",
    "semantic_measure": null,
    "independent_sufficiency": null
  },
  "gui_odyssey": {
    "train_rows_after_quarantine": 3214,
    "train_episodes": 2041,
    "lexical_train_median": 0.07142857142857142,
    "history_oof_accuracy": 0.6197884256378344,
    "history_oof_balanced_accuracy": 0.13792380411919042,
    "history_validation_accuracy": 0.639,
    "majority_validation_accuracy": 0.638,
    "model": "sklearn TFIDF word 1-2grams + LogisticRegression C1; history action types only; no target arguments in features",
    "semantic_measure": null,
    "independent_sufficiency": null
  }
}
```

GUIOdyssey history-type accuracy is 63.9%, versus 63.8% for always predicting the training majority class. This is weak predictive evidence; it cannot support a claim that history independently identifies the next action. Semantic and functional-equivalence values stay null. The train-only lexical thresholds are dataset-specific and cannot be pooled without checking definition and provenance compatibility.
