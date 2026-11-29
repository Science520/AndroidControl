# Representative evaluator examples

These are source-backed transformations, not human-verified semantic conflicts. Original images are unchanged. The complete machine-readable examples retain all original fields and provenance.

## remove_step_instruction

Source `ac:6709:0`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/82/824bb3097f6f1811d49c4b11fa080102cac4ad12c8063095ec7e78f59614ab62.png).

```json
{
  "original_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "transformed_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": null
  },
  "source_action_reference": {
    "action": "click",
    "x": 0.5,
    "y": 0.8596
  },
  "parameters": {
    "fields": [
      "step_instruction"
    ]
  },
  "expected_decision": "retain_source_action_as_reference; identifiability_not_established",
  "validation_status": "verified_transformation"
}
```

## marker_history

Source `ac:6709:0`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/82/824bb3097f6f1811d49c4b11fa080102cac4ad12c8063095ec7e78f59614ab62.png).

```json
{
  "original_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "transformed_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": "[MISSING]",
    "step_instruction": "Click on Add to shopping cart."
  },
  "source_action_reference": {
    "action": "click",
    "x": 0.5,
    "y": 0.8596
  },
  "parameters": {
    "field": "history",
    "marker": "[MISSING]"
  },
  "expected_decision": "retain_source_action_as_reference; identifiability_not_established",
  "validation_status": "verified_transformation"
}
```

## goal_append_instruction

Source `ac:6709:0`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/82/824bb3097f6f1811d49c4b11fa080102cac4ad12c8063095ec7e78f59614ab62.png).

```json
{
  "original_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "transformed_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.\nStep reminder: Click on Add to shopping cart.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "source_action_reference": {
    "action": "click",
    "x": 0.5,
    "y": 0.8596
  },
  "parameters": {
    "source_field": "step_instruction",
    "destination_field": "goal"
  },
  "expected_decision": "source_demonstration_action",
  "validation_status": "verified_transformation"
}
```

## wrong_step_instruction_argument

Source `ac:14672:9`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/f4/f4b852a9403b6f698a9ba158017fe741a9b6e14a17c99bd4e248be30ffc6408e.png).

```json
{
  "original_context": {
    "goal": "In the Booking.com app, Find a Vistara Eco Satandar flight from New Delhi to Chandigarh. Departing on August 1, 2023, at 01:50 p.m. to 02:50 p.m. and returning on August 3, 2023, at 03:30 p.m. to 04:30 p.m.",
    "history": [
      {
        "action": "click",
        "x": 0.4852,
        "y": 0.3212
      },
      {
        "action": "click",
        "x": 0.4417,
        "y": 0.3558
      },
      {
        "action": "click",
        "x": 0.3324,
        "y": 0.1983
      }
    ],
    "step_instruction": "Type Chandigarh in the airport or city search bar"
  },
  "transformed_context": {
    "goal": "In the Booking.com app, Find a Vistara Eco Satandar flight from New Delhi to Chandigarh. Departing on August 1, 2023, at 01:50 p.m. to 02:50 p.m. and returning on August 3, 2023, at 03:30 p.m. to 04:30 p.m.",
    "history": [
      {
        "action": "click",
        "x": 0.4852,
        "y": 0.3212
      },
      {
        "action": "click",
        "x": 0.4417,
        "y": 0.3558
      },
      {
        "action": "click",
        "x": 0.3324,
        "y": 0.1983
      }
    ],
    "step_instruction": "Type hragidnahC in the airport or city search bar"
  },
  "source_action_reference": {
    "action": "type",
    "text": "Chandigarh"
  },
  "parameters": {
    "field": "step_instruction",
    "old": "Chandigarh",
    "new": "hragidnahC",
    "justification": "A unique literal source target argument was replaced; requested text differs from the recorded target. No claim that the goal remains authoritative when corrupted."
  },
  "expected_decision": "retain_source_action_as_reference; identifiability_not_established",
  "validation_status": "verified_action_conflict_not_semantic_recovery"
}
```

## wrong_goal_argument

Source `ac:14672:9`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/f4/f4b852a9403b6f698a9ba158017fe741a9b6e14a17c99bd4e248be30ffc6408e.png).

```json
{
  "original_context": {
    "goal": "In the Booking.com app, Find a Vistara Eco Satandar flight from New Delhi to Chandigarh. Departing on August 1, 2023, at 01:50 p.m. to 02:50 p.m. and returning on August 3, 2023, at 03:30 p.m. to 04:30 p.m.",
    "history": [
      {
        "action": "click",
        "x": 0.4852,
        "y": 0.3212
      },
      {
        "action": "click",
        "x": 0.4417,
        "y": 0.3558
      },
      {
        "action": "click",
        "x": 0.3324,
        "y": 0.1983
      }
    ],
    "step_instruction": "Type Chandigarh in the airport or city search bar"
  },
  "transformed_context": {
    "goal": "In the Booking.com app, Find a Vistara Eco Satandar flight from New Delhi to hragidnahC. Departing on August 1, 2023, at 01:50 p.m. to 02:50 p.m. and returning on August 3, 2023, at 03:30 p.m. to 04:30 p.m.",
    "history": [
      {
        "action": "click",
        "x": 0.4852,
        "y": 0.3212
      },
      {
        "action": "click",
        "x": 0.4417,
        "y": 0.3558
      },
      {
        "action": "click",
        "x": 0.3324,
        "y": 0.1983
      }
    ],
    "step_instruction": "Type Chandigarh in the airport or city search bar"
  },
  "source_action_reference": {
    "action": "type",
    "text": "Chandigarh"
  },
  "parameters": {
    "field": "goal",
    "old": "Chandigarh",
    "new": "hragidnahC",
    "justification": "A unique literal source target argument was replaced; requested text differs from the recorded target. No claim that the goal remains authoritative when corrupted."
  },
  "expected_decision": "retain_source_action_as_reference; identifiability_not_established",
  "validation_status": "verified_action_conflict_not_semantic_recovery"
}
```

## wrong_history_last_action

Source `ac:15917:1`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/bb/bbeb5cbdacb77f6e5632010613e0bd2d2aed2b2cdb3a22a9bb05bfe427484b93.png).

```json
{
  "original_context": {
    "goal": "I want to share this weather forecast of the London with my husband on his gmail account, victoriversen@example.com",
    "history": [
      {
        "action": "back"
      }
    ],
    "step_instruction": "Swipe up to view the weather forecast "
  },
  "transformed_context": {
    "goal": "I want to share this weather forecast of the London with my husband on his gmail account, victoriversen@example.com",
    "history": [
      {
        "action": "home"
      }
    ],
    "step_instruction": "Swipe up to view the weather forecast "
  },
  "source_action_reference": {
    "action": "scroll",
    "direction": "down"
  },
  "parameters": {
    "old": {
      "action": "back"
    },
    "new": {
      "action": "home"
    },
    "justification": "Changed the last observed action type, contradicting the stored demonstration prefix; downstream decision relevance unknown."
  },
  "expected_decision": "retain_source_action_as_reference; identifiability_not_established",
  "validation_status": "verified_provenance_conflict"
}
```

## format_reordered

Source `ac:6709:0`; dataset `android_control`; split `train`. [Original screenshot](../../../../experiments/data_engine/data/android_control/images/82/824bb3097f6f1811d49c4b11fa080102cac4ad12c8063095ec7e78f59614ab62.png).

```json
{
  "original_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "transformed_context": {
    "goal": "I want to schedule the delivery of this \"Matchspel\" ergonomic chair.",
    "history": [],
    "step_instruction": "Click on Add to shopping cart."
  },
  "source_action_reference": {
    "action": "click",
    "x": 0.5,
    "y": 0.8596
  },
  "parameters": {
    "field_order": [
      "step_instruction",
      "history",
      "goal"
    ],
    "field_labels": [
      "Step",
      "Prior actions",
      "Task goal"
    ],
    "content_preserved": true
  },
  "expected_decision": "source_demonstration_action",
  "validation_status": "verified_transformation"
}
```

## Near-miss candidate, not an accepted conflict

`ac:1426:10`: the goal specifies an event at 1 p.m.; the screenshot shows a time dialog with PM selected and visible AM/PM/OK controls. The existing “select PM” alternative need not violate the task. “Select AM” is a separate review candidate based on direct visual inspection, without an invented box, coordinate or element ID. Execution and fallback sufficiency remain independently unverified. See human_review/tasks.json; this candidate is not included as a verified semantic-conflict training record.
