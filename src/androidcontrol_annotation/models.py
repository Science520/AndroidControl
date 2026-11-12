"""Versioned research format, deliberately separate from AndroidControl and LS JSON."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Source(Model):
    dataset: Literal["AndroidControl"]
    episode_id: str
    step_index: int = Field(ge=0)
    source_shard: str
    source_record_index: int = Field(ge=0)
    source_checksum: dict
    source_memberships: list[str]
    source_split_raw: dict
    image_relpath: str
    image_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    app_or_package: str
    app_identity_provenance: str
    source_manifest_id: str
    importer_version: str


class ObservationSpec(Model):
    scope: Literal["screen_local_next_action"] = "screen_local_next_action"
    model_visible: list[Literal["raw_screenshot", "variant_instruction"]] = ["raw_screenshot", "variant_instruction"]
    history_policy: Literal["none"] = "none"


class Reference(Model):
    goal_original: str
    step_instruction_original: str
    action_original: dict
    accessibility_reference: dict
    context_reference: dict


class AcceptedAction(Model):
    action_type: Literal["click"] = "click"
    target_id: str
    bbox_xyxy_pixels: list[float] = Field(min_length=4, max_length=4)
    representative_xy_pixels: list[float] = Field(min_length=2, max_length=2)
    node_ref: dict | None = None
    evidence_note: str = Field(min_length=1)
    target_origin: Literal["manual_visible_grounding", "source_action_observed"]
    verification_level: Literal["manual_visible_unexecuted", "source_action_observed_human_target_checked"]


class ActionSets(Model):
    A: list[AcceptedAction] = Field(min_length=1, max_length=1)
    B: list[AcceptedAction] = Field(min_length=1, max_length=1)


class Variant(Model):
    variant_id: Literal["A1", "A2", "B1", "B2"]
    intent_id: Literal["A", "B"]
    action_set_id: Literal["A", "B"]
    instruction: str = Field(min_length=1)
    language: str = Field(min_length=2)
    text_origin: Literal["source_exact", "human_paraphrase", "human_counterfactual", "source_correction"]
    source_text_reference: str | None = None
    image_sha256: str


class Semantics(Model):
    contrast_type: Literal["object", "attribute", "function", "spatial", "condition_or_scope", "other"]
    decisive_difference: str = Field(min_length=1)
    a_paraphrases_equivalent: bool
    b_paraphrases_equivalent: bool
    action_sets_distinct: bool
    screen_sufficient: bool
    targets_checked: bool


class Lineage(Model):
    source_family_id: str | None
    family_provenance: str
    duplicate_cluster_id: str
    protocol_pilot: bool
    candidate_sampling_seed: int
    sampling_rule_version: str


class Review(Model):
    status: Literal["approved"]
    annotator_id: str
    reviewer_id: str
    review_type: Literal["self_review", "independently_reviewed"]
    review_source_revision_hash: str
    approved_revision_hash: str
    confidence: Literal["high", "medium", "low"]
    reason_codes: list[str]
    notes: str
    created_at: str
    updated_at: str
    reviewed_at: str
    source_annotation_id: int
    review_annotation_id: int
    source_revision: int
    checkpoint_id: str
    review_project_id: int


class Group(Model):
    schema_version: Literal["1.0.0"]
    group_id: str
    revision: int = Field(ge=1)
    source: Source
    observation_spec: ObservationSpec
    source_reference: Reference
    action_sets: ActionSets
    variants: list[Variant] = Field(min_length=4, max_length=4)
    semantics: Semantics
    lineage: Lineage
    review: Review
