"""Shared definitions for the stage-3 training conditions (version ctx-v1.1). lora/train_masked.py and cross_condition/interventions.py
are imported, never edited.
  mixNN      step instruction present in NN% of training examples (others: screenshot only), same 4,000 steps and order as A/B/C
  lowlevel   goal + previous actions + step instruction (the usual "low-level" setting)"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent; RR = HERE.parents[1]; sys.path.insert(0, str(RR / 'lora')); sys.path.insert(0, str(RR / 'cross_condition')); sys.path.insert(0, str(RR / 'cross_condition/wrong_instruction'))
import interventions as IV  # noqa: E402
TAIL = IV.TAIL; hist = IV.hist
LOWLEVEL = lambda v: f"Goal: {v['goal']}\nPrevious actions:\n{hist(v['history'])}\nInstruction: {v['step_instruction']}\n{TAIL}"
# evaluation cells: id -> (fields allowed from the recipient, donor field or None, builder(view, donor_text))
CELLS = {
    'I0': ((), None, lambda v, d: IV.user_text(v, 'I0')), 'I1': (('goal',), None, lambda v, d: IV.user_text(v, 'I1')), 'I2': (('goal', 'history'), None, lambda v, d: IV.user_text(v, 'I2')),
    'I3': (('step_instruction',), None, lambda v, d: IV.user_text(v, 'I3')), 'I0_Cm': ((), None, lambda v, d: IV.user_text(v, 'I0_Cm')),
    'I3_wrongstep_mismatched': ((), 'step_instruction', lambda v, d: IV.user_text({'step_instruction': d}, 'I3')),
    'I4': (('goal', 'history', 'step_instruction'), None, lambda v, d: LOWLEVEL(v)),
    'I4_step_none': (('goal', 'history'), None, lambda v, d: LOWLEVEL({**v, 'step_instruction': 'none'})),
    'I4_goalhist_none': (('step_instruction',), None, lambda v, d: f"Goal: none\nPrevious actions:\nnone\nInstruction: {v['step_instruction']}\n{TAIL}"),
    'I4_wrongstep_mismatched': (('goal', 'history'), 'step_instruction', lambda v, d: LOWLEVEL({**v, 'step_instruction': d})),
}
DESIGN = {'mix': ['I0', 'I0_Cm', 'I1', 'I2', 'I3_wrongstep_mismatched'],            # native-with-instruction (I3) is generated at the end of training
          # native (I4) likewise. ctx-v1.1 (28 Nov, before any run): I1 and I3_wrongstep_mismatched added for lowlevel, see training_experiments_design.md
          'lowlevel': ['I2', 'I4_step_none', 'I3', 'I4_goalhist_none', 'I0', 'I4_wrongstep_mismatched', 'I1', 'I3_wrongstep_mismatched']}
INPUT_FIELDS = ('source_id', 'episode_id', 'screenshot', 'screenshot_sha256', 'goal', 'step_instruction', 'history')


def train_text(mode):
    def user_text(r, condition):
        if mode == 'lowlevel': return LOWLEVEL(r)
        return IV.user_text(r, 'I3') if r.get('ctx_step', True) else IV.user_text(r, 'I0')   # evaluation rows carry no flag: instruction shown
    return user_text
