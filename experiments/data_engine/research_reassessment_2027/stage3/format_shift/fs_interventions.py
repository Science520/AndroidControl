"""Format-shift interventions, version fs-v1. The INFORMATION given to the model is exactly that of its native prompt; only the
field label, the field order, or the field in which the same text is placed changes. ../../cross_condition/interventions.py (frozen)
is imported for the native builders and is not edited."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'cross_condition'))
import interventions as IV  # noqa: E402
TAIL = IV.TAIL; hist = IV.hist
# cell id: (trained condition it is for, fields it may see, builder, description)
CELLS = {
    'C_rename': ('step', ('step_instruction',), lambda v: f"Task: {v['step_instruction']}\n{TAIL}", "label 'Instruction' renamed to 'Task'"),
    'C_reorder': ('step', ('step_instruction',), lambda v: f"{TAIL}\nInstruction: {v['step_instruction']}", 'closing sentence moved before the instruction field'),
    'C_altfield': ('step', ('step_instruction',), lambda v: f"Goal: {v['step_instruction']}\n{TAIL}", "the step instruction placed in the 'Goal' field"),
    'B_rename': ('goal_history', ('goal', 'history'), lambda v: f"Task: {v['goal']}\nAction history:\n{hist(v['history'])}\n{TAIL}", "labels renamed to 'Task' and 'Action history'"),
    'B_reorder': ('goal_history', ('goal', 'history'), lambda v: f"Previous actions:\n{hist(v['history'])}\nGoal: {v['goal']}\n{TAIL}", 'history field placed before the goal field'),
    'B_altfield': ('goal_history', ('goal', 'history'), lambda v: f"Instruction: {v['goal']}\nPrevious actions:\n{hist(v['history'])}\n{TAIL}", "the goal placed in the 'Instruction' field, history kept"),
}
NATIVE = {'step': 'I3', 'goal_history': 'I2'}


def user_text(row, cell):
    cond, allowed, build, _ = CELLS[cell]; return build({k: row[k] for k in allowed})


def same_information(row, cell):
    """every piece of text the native prompt gives is present verbatim, and nothing else from the row is"""
    cond, allowed, _, _ = CELLS[cell]; t = user_text(row, cell); nat = IV.user_text(row, NATIVE[cond])
    parts = [row['step_instruction']] if cond == 'step' else [row['goal']] + [IV.dumps(a) for a in row['history']]
    return all(p in t and p in nat for p in parts) and (cond != 'goal_history' or bool(row['history']) or 'none' in t)
