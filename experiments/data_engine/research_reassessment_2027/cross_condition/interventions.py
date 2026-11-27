"""Inference-time input interventions. FROZEN before the full run (see cross_condition_protocol.md).

Every intervention changes ONLY the text of the user turn. System prompt, image, image preprocessing, message structure
(system, then user = [image, text]), decoding and scoring are those of lora/train_masked.py and are not touched here.
A builder receives only the fields it is allowed to see, so the target action can never reach a prompt by mistake.
"""
import json
dumps = lambda x: json.dumps(x, ensure_ascii=False, separators=(',', ':'))
TAIL = 'Choose the next action.'
hist = lambda h: '\n'.join(f'{i + 1}. {dumps(a)}' for i, a in enumerate(h)) or 'none'

# id: (allowed fields, builder, description)
INTERVENTIONS = {
    # canonical formats = the exact training prompts of the four trained conditions ("field removed" when used as an ablation)
    'I0': ((), lambda v: TAIL, 'screenshot only (training prompt of A)'),
    'I1': (('goal',), lambda v: f"Goal: {v['goal']}\n{TAIL}", 'screenshot + goal (training prompt of the goal-only diagnostic)'),
    'I2': (('goal', 'history'), lambda v: f"Goal: {v['goal']}\nPrevious actions:\n{hist(v['history'])}\n{TAIL}", 'screenshot + goal + <=3 previous actions (training prompt of B)'),
    'I3': (('step_instruction',), lambda v: f"Instruction: {v['step_instruction']}\n{TAIL}", 'screenshot + step instruction (training prompt of C)'),
    # explicit missing-information marker inside B's trained template ("none" is the marker B's template already uses for an empty history)
    'I0_Bm': ((), lambda v: f"Goal: none\nPrevious actions:\nnone\n{TAIL}", "B template, goal and history both replaced by 'none'"),
    'I1_Bm': (('goal',), lambda v: f"Goal: {v['goal']}\nPrevious actions:\nnone\n{TAIL}", "B template, history replaced by 'none'"),
    'IH_Bm': (('history',), lambda v: f"Goal: none\nPrevious actions:\n{hist(v['history'])}\n{TAIL}", "B template, goal replaced by 'none', history kept"),
    # explicit missing-information marker inside C's trained template, and the goal placed in C's instruction slot
    'I0_Cm': ((), lambda v: f"Instruction: none\n{TAIL}", "C template, instruction replaced by 'none'"),
    'I1_Cs': (('goal',), lambda v: f"Instruction: {v['goal']}\n{TAIL}", "C template, episode goal placed in the instruction slot"),
}
NATIVE = {'screen': 'I0', 'goal_history': 'I2', 'step': 'I3'}


def user_text(row, iid):
    allowed, build, _ = INTERVENTIONS[iid]
    return build({k: row[k] for k in allowed})
