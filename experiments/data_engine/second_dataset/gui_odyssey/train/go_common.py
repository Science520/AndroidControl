"""GUIOdyssey variant of the AndroidControl training/evaluation code. lora/train_masked.py is imported and NOT edited; three module
attributes are replaced before use because the action set differs: the system prompt, the list of action types, and the validity
check of the strict parser. Scoring rules for shared actions are unchanged (pointer tolerance 0.14, exact scroll direction,
case-insensitive typed text; home, back, recent_apps, complete and incomplete are scored on type alone)."""
import math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[4]; RR = ROOT / 'experiments/data_engine/research_reassessment_2027'
sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(RR / 'cross_condition'))
import train_masked as T  # noqa: E402
SYSTEM = ('You control an Android device. Given one screenshot and the information below, return only one JSON action. Supported schemas: '
          '{"action":"click","x":x,"y":y} and {"action":"long_press","x":x,"y":y} with coordinates normalized from 0 to 1; '
          '{"action":"scroll","direction":"up"} with direction up, down, left or right; {"action":"type","text":"..."}; '
          '{"action":"back"}; {"action":"home"}; {"action":"recent_apps"}; {"action":"complete"}; {"action":"incomplete"}. Do not include explanations.')
TYPES = ['click', 'long_press', 'scroll', 'type', 'back', 'home', 'recent_apps', 'complete', 'incomplete']


def valid(x):
    if not isinstance(x, dict): return False
    t = x.get('action'); num = lambda v: type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1
    if t in ('click', 'long_press'): return set(x) == {'action', 'x', 'y'} and num(x['x']) and num(x['y'])
    if t == 'scroll': return set(x) == {'action', 'direction'} and x['direction'] in ('up', 'down', 'left', 'right')
    if t == 'type': return set(x) == {'action', 'text'} and isinstance(x['text'], str)
    return t in ('back', 'home', 'recent_apps', 'complete', 'incomplete') and set(x) == {'action'}


def patch():
    T.SYSTEM = SYSTEM; T.TYPES = TYPES; T.valid = valid; T.HERE = HERE; return T
