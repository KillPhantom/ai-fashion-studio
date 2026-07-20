"""Normalized provider protocols.

The protocols are capability-scoped so a provider can implement only the
stages it supports. The mock provider implements every stage; the OpenAI
adapter implements analysis, evaluation, and scene editing, while virtual
try-on (Milestone 3) and video (Milestone 4) arrive with their own adapters.
"""

from __future__ import annotations

from typing import Any, Protocol

from ..models import (
    CandidateSet,
    EvaluationSet,
    ProductAssetBundle,
    ProductSpecification,
    RankingResult,
    SceneEditRecord,
    VideoEvaluation,
    VideoRecord,
)


class ProductAnalyzer(Protocol):
    name: str

    def analyze(
        self, bundle: ProductAssetBundle, product_image: Any = None
    ) -> ProductSpecification: ...


class CandidateGenerator(Protocol):
    name: str

    def generate_candidates(
        self,
        product_image: Any,
        model_image: Any,
        specification: ProductSpecification,
        *,
        count: int,
        seed: int,
        run_id: str,
    ) -> tuple[Any, CandidateSet]: ...


class ImageEvaluator(Protocol):
    name: str

    def evaluate_candidates(
        self,
        candidates: Any,
        candidate_set: CandidateSet,
        specification: ProductSpecification | None = None,
    ) -> EvaluationSet: ...


class SceneEditor(Protocol):
    name: str

    def edit_scene(
        self,
        image: Any,
        *,
        instruction: str,
        specification: ProductSpecification,
        ranking: RankingResult,
    ) -> tuple[Any, SceneEditRecord]: ...


class VideoAnimator(Protocol):
    name: str

    def animate(
        self,
        selected_image: Any,
        ranking: RankingResult,
        *,
        duration_seconds: int,
        fps: int,
    ) -> tuple[Any, VideoRecord]: ...


class VideoEvaluator(Protocol):
    name: str

    def evaluate_video(self, video: VideoRecord) -> VideoEvaluation: ...


class FashionProvider(
    ProductAnalyzer,
    CandidateGenerator,
    ImageEvaluator,
    VideoAnimator,
    VideoEvaluator,
    Protocol,
):
    """Full-pipeline provider; retained for the zero-cost mock provider."""
