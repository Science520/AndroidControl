"""Wrong-context interventions, version wi-v1. A separate interface: ../interventions.py (frozen) is imported, not edited.

The prompt LAYOUT is one of the frozen canonical layouts (I3 = step-instruction layout, I2 = goal + history layout). Only the
text placed in one field comes from a DONOR step of a different episode. Everything else is the recipient's own.
A builder receives a dict holding exactly the fields that layout may see, so no target can reach a prompt."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import interventions as IV  # noqa: E402

# cell id -> (canonical layout, donor field, pairing scheme, function building the allowed view)
CELLS = {
    'I3_wrongstep_random': ('I3', 'step_instruction', 'random', lambda rec, don: {'step_instruction': don['step_instruction']}),
    'I3_wrongstep_mismatched': ('I3', 'step_instruction', 'mismatched', lambda rec, don: {'step_instruction': don['step_instruction']}),
    'I2_wronggoal_random': ('I2', 'goal', 'random', lambda rec, don: {'goal': don['goal'], 'history': rec['history']}),
    'I2_wronggoal_mismatched': ('I2', 'goal', 'mismatched', lambda rec, don: {'goal': don['goal'], 'history': rec['history']}),
}
# which cells each trained condition runs, and whether the layout is the one it was trained on
DESIGN = {'step': [('I3_wrongstep_random', 'native layout'), ('I3_wrongstep_mismatched', 'native layout')],
          'screen': [('I3_wrongstep_random', 'OOD layout'), ('I3_wrongstep_mismatched', 'OOD layout')],
          'goal_history': [('I2_wronggoal_random', 'native layout'), ('I2_wronggoal_mismatched', 'native layout'), ('I3_wrongstep_random', 'OOD layout')]}
INPUT_FIELDS = ('source_id', 'episode_id', 'screenshot', 'screenshot_sha256', 'goal', 'step_instruction', 'history')  # the only row fields the generator keeps


def user_text(cell, rec, don):
    layout, field, scheme, view = CELLS[cell]; v = view(rec, don); assert set(v) == set(IV.INTERVENTIONS[layout][0])
    return IV.user_text(v, layout)
