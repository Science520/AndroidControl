---
license: apache-2.0
task_categories:
  - robotics
  - visual-question-answering
tags:
  - gui-agent
  - mobile
  - trajectory
  - multi-step
  - grounding
  - android
  - open-source-apps
pretty_name: Uni-GUI-OpenMobile
size_categories:
  - 1K<n<10K
---

# Uni-GUI-OpenMobile

A mobile GUI agent trajectory dataset collected on open-source Android applications via AndroidWorld, used as part of the training data for [UI-MOPD](https://huggingface.co/UI-MOPD) (Multi-platform On-Policy Distillation for Continual GUI Agent Learning).

## Dataset Statistics

| Metric | Value |
|--------|-------|
| Trajectories | 2,640 |
| Total Steps | ~25.9K |
| Platform | Android Mobile (1080x2400) |
| Applications | 19 open-source apps |
| Coordinate System | Normalized to [0, 1000] |

## Applications

| App | Count | Description |
|-----|-------|-------------|
| `settings` | 305 | Device settings adjustment |
| `simple calendar pro` | 251 | Calendar event management |
| `markor` | 223 | Markdown note editing |
| `simple sms messenger` | 210 | SMS/messaging tasks |
| `joplin` | 207 | Note-taking and organization |
| `pro expense` | 203 | Expense tracking and logging |
| `tasks` | 197 | Task/todo management |
| `broccoli-recipe app` | 181 | Recipe management |
| `retro music` | 155 | Music player operations |
| `files` | 127 | File management |
| `osmand` | 107 | Map/navigation |
| `chrome` | 101 | Web browsing |
| `clock` | 81 | Clock/timer/stopwatch |
| `vlc` | 72 | Media playback |
| `contacts` | 58 | Contact management |
| `audio recorder` | 54 | Audio recording |
| `camera` | 45 | Camera operations |
| `simple draw pro` | 43 | Drawing/sketching |
| `opentracks` | 20 | Fitness tracking |

## Data Format

Each trajectory is stored as a directory:

```
<episode_id>/
  task.json              # Trajectory with metadata and step records
  screenshot_step0.png   # Screenshots indexed by step
  screenshot_step1.png
  ...
```

### task.json Structure

```json
{
  "task": "OpenMobile",
  "app": "pro expense",
  "app_package": "com.arduia.expense",
  "app_packages": ["com.arduia.expense"],
  "screen_resolution": [1080, 2400],
  "query": "In Pro Expense, log a 'Social' expense of 125 named 'Team Dinner'...",
  "episode_id": "split1_1004_ExpenseAddMultipleFromGallery",
  "device": "mobile",
  "data": [
    {
      "step": 0,
      "query": "...",
      "thought": "Structured reasoning trace",
      "action": "Action description in natural language",
      "plan": {
        "name": "mobile_use",
        "arguments": {
          "action": "swipe",
          "coordinate": [500, 800],
          "coordinate2": [500, 200]
        }
      },
      "screenshot": "screenshot_step0.png"
    }
  ]
}
```

## Action Space

| Action | Description |
|--------|-------------|
| `click` | Tap at coordinate |
| `long_press` | Long press at coordinate |
| `swipe` | Swipe between two coordinates |
| `type` | Input text |
| `system_button` | Press system key (home, back, etc.) |
| `wait` | Wait for UI response |
| `answer` | Provide answer to a query |
| `terminate` | End task |

## Usage

```python
from datasets import load_dataset

dataset = load_dataset("UI-MOPD/Uni-GUI-OpenMobile")
```

Or clone directly:

```bash
git clone https://huggingface.co/datasets/UI-MOPD/Uni-GUI-OpenMobile
```

## Citation

```bibtex
@misc{lian2026uimopdmultiplatformonpolicydistillation,
      title={UI-MOPD: Multi-Platform On-Policy Distillation for Continual GUI Agent Learning}, 
      author={Niu Lian and Alan Chen and Zhehao Yu and Chengzhen Duan and Fazhan Liu and Hui Liu and Pei Fu and Jian Luan and Yaowei Wang and Shu-Tao Xia and Jinpeng Wang},
      year={2026},
      eprint={2607.04425},
      archivePrefix={arXiv},
      primaryClass={cs.CL},
      url={https://arxiv.org/abs/2607.04425}, 
}
```

## License

Apache 2.0
