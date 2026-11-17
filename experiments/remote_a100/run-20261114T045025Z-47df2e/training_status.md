# Training not launched

The canonical pilot has 19 groups from 15 episodes. The existing split feasibility planner was run for seeds 13, 37, 71 with episode and exact-image isolation. It does not train.

- Seed 13: small_heldout_split; independent components 15; group counts {'test': 4, 'validation': 3, 'train': 12}.
- Seed 37: small_heldout_split; independent components 15; group counts {'test': 4, 'validation': 3, 'train': 12}.
- Seed 71: small_heldout_split; independent components 15; group counts {'test': 3, 'validation': 3, 'train': 13}.

The four sampling strategies have equal example counts but their per-image exposures are not automatically matched; inspect training_feasibility.json. With only four unique variants per group, requiring quartet preservation and exact per-image exposure can make the arms identical. A nontrivial matched comparison is not yet established. Active token/optimizer budgets are unverified without the pinned processor. Do not launch this unmatched design or claim significance from this pilot. Zero-shot evaluation must complete, and user confirmation is required before any training.
