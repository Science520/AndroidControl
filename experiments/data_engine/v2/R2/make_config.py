"""Label config v2 for the relational-candidate review: separates target correctness from box geometry."""
TARGET = [  # (export code, text shown)
    ("correct_tight", "Correct target, tightly localized"),
    ("correct_but_overinclusive", "Correct target is included, but the box contains unnecessary surrounding content"),
    ("correct_but_underinclusive", "Correct target is only partially covered"),
    ("correct_but_contains_multiple_controls", "Correct target is included, but other independently interactive controls are also enclosed"),
    ("wrong_target", "The proposal points to the wrong UI element"),
    ("target_not_on_this_screen", "The intended target does not exist on this screenshot"),
    ("no_single_target", "The instruction has no single spatial target (scroll, type, back, wait, ...) or no box was proposed"),
    ("uncertain", "Cannot determine from the screenshot"),
]
GEOMETRY = [
    ("tight", "Tight: edges follow the target"),
    ("slightly_loose", "Slightly loose: small margin, nothing else of note inside"),
    ("overinclusive", "Overinclusive: clearly larger than the target"),
    ("underinclusive", "Underinclusive: cuts off part of the target"),
    ("severely_misaligned", "Severely misaligned: mostly off the target"),
    ("not_assessable", "Not assessable: no box, no single target, or target identity unclear"),
]
RELATION = ["different_intents_both_valid_here", "same_intent_paraphrase", "needs_history_to_decide", "conflicting_labels", "B_not_applicable_on_this_screen", "unclear"]
DECISION = ["approve_relation", "reject", "needs_second_review"]
GUIDE = [
    "Target correctness and box geometry are two separate judgements. Answer both for A and for B.",
    "A box can contain the correct target and still be too large: choose a 'correct_but_...' option, not 'correct_tight' and not 'wrong_target'.",
    "A box can overlap the target without covering enough of it: that is 'correct_but_underinclusive'.",
    "Two adjacent controls inside one box are not one correctly localized target: choose 'correct_but_contains_multiple_controls'.",
    "A rectangle marks an apparent visual target. It is not a verified executable click region.",
    "If you cannot tell which control is meant, choose 'uncertain'. Do not infer how the app behaves from a static screenshot.",
    "The blue/orange boxes on the proposal copy are machine proposals and never change. If a box is not tight, draw your own corrected rectangle on the ORIGINAL screenshot (A_human_corrected / B_human_corrected).",
]


def choices(name, opts, title):
    body = "".join(f'<Choice value="{code}: {text}" alias="{code}"/>' for code, text in opts)
    return f'<Header value="{title}"/><Choices name="{name}" toName="image" choice="single" required="true" showInline="false">{body}</Choices>'


def simple(name, opts, title):
    body = "".join(f'<Choice value="{o}"/>' for o in opts)
    return f'<Header value="{title}"/><Choices name="{name}" toName="image" choice="single" required="true">{body}</Choices>'


def config():
    g = "".join(f'<Header size="5" value="{i + 1}. {t}"/>' for i, t in enumerate(GUIDE))
    return ("<View>"
            '<Header value="Machine-generated candidate. Nothing is pre-approved. Decide from the screenshots."/>'
            f'<View style="border:1px solid #bbb; padding:8px; margin-bottom:8px"><Header size="4" value="How to judge the boxes"/>{g}</View>'
            '<Text name="hyp" value="$hypothesis"/>'
            '<Header value="A. Source instruction on this screenshot (exact):"/><Text name="ia" value="$source_instruction"/>'
            '<Header value="B. Proposed alternative instruction (exact text of the partner record):"/><Text name="ib" value="$alternative_instruction"/>'
            '<Header value="Original screenshot (unchanged). Draw corrected human rectangles here when a machine box is not tight."/>'
            '<Image name="image" value="$image" zoom="true"/>'
            '<RectangleLabels name="human_corrected_box" toName="image" canRotate="false">'
            '<Label value="A_human_corrected" background="#0e7490"/><Label value="B_human_corrected" background="#a21caf"/></RectangleLabels>'
            '<Header value="Machine proposal on a copy (immutable): blue = window at A\'s recorded action point, orange = where B\'s action point lands"/>'
            '<Image name="proposal" value="$image_proposal" zoom="true"/>'
            '<Text name="mba" value="$machine_box_a_text"/><Text name="mbb" value="$machine_box_b_text"/>'
            '<Header value="Partner record\'s own screenshot (where instruction B was actually given)"/>'
            '<Image name="partner" value="$partner_image" zoom="true"/>'
            '<Text name="prov" value="$provenance_text"/>'
            + simple("relation", RELATION, "1. What is the relationship between A and B on the ORIGINAL screenshot?")
            + choices("b_target_localization", TARGET, "2. Is B's intended target correctly localized by the orange proposal box?")
            + choices("b_box_geometry", GEOMETRY, "3. How precise is the proposed ORANGE (B) box geometry?")
            + choices("a_target_localization", TARGET, "4. Is A's intended target correctly localized by the blue proposal box?")
            + choices("a_box_geometry", GEOMETRY, "5. How precise is the proposed BLUE (A) box geometry?")
            + simple("decision", DECISION, "6. Final decision")
            + '<Header value="Optional: corrected wording for B, and notes"/>'
            '<TextArea name="b_corrected" toName="image" rows="2"/><TextArea name="notes" toName="image" rows="2"/>'
            "</View>")


if __name__ == "__main__":
    import pathlib
    pathlib.Path(__file__).with_name("label_config.xml").write_text(config())
    print("written", len(config()), "chars")
