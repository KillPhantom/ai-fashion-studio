"""Serializable Milestone 1 contracts.

The contracts intentionally contain metadata rather than image tensors. Media
travels through ComfyUI's native IMAGE and VIDEO connections while these models
retain identity, provenance, scores, and export information.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

SCHEMA_VERSION = "1.0.0"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True, slots=True)
class AssetRef:
    asset_id: str
    kind: str
    sha256: str
    media_type: str = "image/rgb-tensor"
    path: str | None = None


@dataclass(frozen=True, slots=True)
class ProductAssetBundle:
    run_id: str
    product_name: str
    product_description: str
    front: AssetRef
    model_reference: AssetRef
    created_at: str = field(default_factory=utc_now_iso)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ProductSpecification:
    category: str
    primary_color: str
    fit: str
    sleeve: str
    must_preserve: tuple[str, ...]
    forbidden_changes: tuple[str, ...]
    analyzer: str = "mock"
    estimated_cost_usd: str = "0.00"
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class CandidateRecord:
    candidate_id: str
    provider: str
    model: str
    seed: int
    index: int
    status: str = "completed"
    latency_ms: int = 0
    estimated_cost_usd: str = "0.00"


@dataclass(frozen=True, slots=True)
class CandidateSet:
    run_id: str
    candidates: tuple[CandidateRecord, ...]
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ImageEvaluation:
    candidate_id: str
    garment_fidelity: float
    anatomy_quality: float
    model_identity: float
    aesthetic_quality: float
    technical_image_quality: float
    issues: tuple[str, ...]
    decision: str

    @property
    def final_score(self) -> float:
        return round(
            0.45 * self.garment_fidelity
            + 0.20 * self.anatomy_quality
            + 0.15 * self.model_identity
            + 0.10 * self.aesthetic_quality
            + 0.10 * self.technical_image_quality,
            2,
        )


@dataclass(frozen=True, slots=True)
class EvaluationSet:
    run_id: str
    evaluations: tuple[ImageEvaluation, ...]
    evaluator: str = "mock"
    estimated_cost_usd: str = "0.00"
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        for item, evaluation in zip(payload["evaluations"], self.evaluations):
            item["final_score"] = evaluation.final_score
        return payload


@dataclass(frozen=True, slots=True)
class RankingResult:
    run_id: str
    selected_candidate_id: str
    selected_index: int
    selected_score: float
    ordered_candidate_ids: tuple[str, ...]
    formula_version: str = "garment-first-v1"
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class SceneEditRecord:
    edit_id: str
    run_id: str
    source_candidate_id: str
    provider: str
    model: str
    instruction: str
    status: str = "completed"
    latency_ms: int = 0
    estimated_cost_usd: str = "0.00"
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class VideoRecord:
    run_id: str
    video_id: str
    source_candidate_id: str
    provider: str
    model: str
    duration_seconds: int
    fps: int
    frame_count: int
    status: str = "completed"
    estimated_cost_usd: str = "0.00"
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class VideoEvaluation:
    video_id: str
    product_color_stability: float
    garment_structure_stability: float
    face_identity_stability: float
    anatomy_quality: float
    temporal_flicker: float
    issues: tuple[str, ...]
    decision: str
    evaluator: str = "mock"
    schema_version: str = SCHEMA_VERSION

    @property
    def total_score(self) -> float:
        return round(
            0.25 * self.product_color_stability
            + 0.25 * self.garment_structure_stability
            + 0.20 * self.face_identity_stability
            + 0.15 * self.anatomy_quality
            + 0.15 * self.temporal_flicker,
            2,
        )

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["total_score"] = self.total_score
        return payload


@dataclass(frozen=True, slots=True)
class RunManifest:
    run_id: str
    status: str
    product_bundle: ProductAssetBundle
    product_specification: ProductSpecification
    candidate_set: CandidateSet
    evaluations: EvaluationSet
    ranking: RankingResult
    video: VideoRecord
    video_evaluation: VideoEvaluation
    output_assets: tuple[AssetRef, ...]
    workflow_version: str = "mock-vertical-slice-v1"
    created_at: str = field(default_factory=utc_now_iso)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["evaluations"] = self.evaluations.to_dict()
        payload["video_evaluation"] = self.video_evaluation.to_dict()
        return payload
