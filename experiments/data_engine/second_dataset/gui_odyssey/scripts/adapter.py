"""GUIOdyssey -> common experimental schema (CPU). Reads ONLY eligible episodes (train in all four official splits).
Nothing is invented: every text field is copied; a missing field stays None. Original step and episode records are kept under `original`.

Action mapping (documented in gui_odyssey_schema_audit.md):
  CLICK [[x,y],[x,y]]      -> {"action":"click","x":x/1000,"y":y/1000}
  CLICK KEY_HOME/KEY_BACK  -> {"action":"home"} / {"action":"back"}
  CLICK KEY_APPSELECT      -> {"action":"recent_apps"}            (no AndroidControl counterpart)
  LONG_PRESS [[x,y],..]    -> {"action":"long_press","x","y"}     (first point)
  SCROLL [[x1,y1],[x2,y2]] -> {"action":"scroll","direction":d}   d = direction the CONTENT moves into view, i.e. opposite to the finger:
                              finger up -> "down". This is AndroidControl's convention (there, "swipe up" is labelled "down" in 267 of 270 cases).
  TEXT "s"                 -> {"action":"type","text":s}
  COMPLETE / INCOMPLETE    -> {"action":"complete"} / {"action":"incomplete"}   (no AndroidControl counterpart)"""
import collections, json, pathlib
D = pathlib.Path(__file__).resolve().parents[1]; elig = json.loads((D / 'eligible_episode_ids.json').read_text()); sealed = set(json.loads((D / 'sealed_episode_ids.json').read_text()))


def target(s):
    a, i = s['action'], s['info']
    if a == 'CLICK':
        if isinstance(i, str): return {'KEY_HOME': {'action': 'home'}, 'KEY_BACK': {'action': 'back'}, 'KEY_APPSELECT': {'action': 'recent_apps'}}[i]
        return {'action': 'click', 'x': round(i[0][0] / 1000, 4), 'y': round(i[0][1] / 1000, 4)}
    if a == 'LONG_PRESS': return {'action': 'long_press', 'x': round(i[0][0] / 1000, 4), 'y': round(i[0][1] / 1000, 4)}
    if a == 'SCROLL':
        (x1, y1), (x2, y2) = i[0], i[-1]; dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0: return {'action': 'scroll', 'direction': None}
        return {'action': 'scroll', 'direction': ('down' if dy < 0 else 'up') if abs(dy) >= abs(dx) else ('right' if dx < 0 else 'left')}
    if a == 'TEXT': return {'action': 'type', 'text': i}
    return {'COMPLETE': {'action': 'complete'}, 'INCOMPLETE': {'action': 'incomplete'}}[a]


out = []; problems = collections.Counter()
for e in elig:
    assert e not in sealed; ep = json.loads((D / 'raw/annotations' / f'{e}.json').read_text()); assert ep['episode_id'] == e
    steps = ep['steps']; assert [s['step'] for s in steps] == list(range(len(steps))) and ep['step_length'] == len(steps); tg = []
    for s in steps:
        try: tg.append(target(s))
        except Exception: tg.append(None); problems['unmappable_action'] += 1
    for k, s in enumerate(steps):
        txt = lambda f: (s.get(f) if isinstance(s.get(f), str) and s.get(f).strip() else None)
        out.append({'dataset_id': 'gui_odyssey', 'source_id': f'go:{e}:{k}', 'episode_id': e, 'step_id': k, 'episode_length': len(steps), 'screenshot': f'experiments/data_engine/second_dataset/gui_odyssey/screenshots/{s["screenshot"]}',
                    'screenshot_file': s['screenshot'], 'goal': ep['task_info'].get('instruction') or None, 'goal_task': ep['task_info'].get('task') or None, 'step_instruction': txt('low_level_instruction'),
                    'history': [t for t in tg[max(0, k - 3):k]], 'target': tg[k], 'apps': ep['task_info'].get('app'), 'category': ep['task_info'].get('category'), 'meta_task': ep['task_info'].get('meta_task'),
                    'device_name': ep['device_info'].get('device_name'), 'device_w': ep['device_info'].get('w'), 'device_h': ep['device_info'].get('h'), 'sam2_bbox': s.get('sam2_bbox') or None,
                    'provenance': {'hub_repo': 'hflqf88888/GUIOdyssey', 'revision': '61632d0f3f4d51d7e9561ce4f84347dd06b2019d', 'annotation_file': f'annotations/{e}.json', 'official_split_membership': 'train in random, task, device and app splits',
                                   'step_instruction_origin': 'GPT-4o generated from the goal, the screenshot AND the ground-truth action (paper Sec. 8.3)', 'goal_origin': 'template filled and rewritten by GPT-4 (paper Sec. 3.2)'},
                    'original': {'action': s['action'], 'info': s['info'], 'ps': s.get('ps'), 'context': s.get('context'), 'intention': s.get('intention'), 'description': s.get('description')}})
(D / 'common/records_eligible.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out)); print(json.dumps({'episodes': len(elig), 'steps': len(out), 'problems': dict(problems)}))
