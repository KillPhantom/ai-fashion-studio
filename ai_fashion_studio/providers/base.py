"""Normalized provider protocols."""

from __future__ import annotations

from typing import Any, Protocol

from ..models import (
    CandidateSet,
    EvaluationSet,
    ProductAssetBundle,
    ProductSpecification,
    RankingResult,
    VideoEvaluation,
    VideoRecord,
)


class FashionProvider(Protocol):
    name: str

    def analyze(self, bundle: ProductAssetBundle) -> ProductSpecification: ...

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

    def evaluate_candidates(
        self, candidates: Any, candidate_set: CandidateSet
    ) -> EvaluationSet: ...

    def animate(
        self,
        selected_image: Any,
        ranking: RankingResult,
        *,
        duration_seconds: int,
        fps: int,
    ) -> tuple[Any, VideoRecord]: ...

    def evaluate_video(self, video: VideoRecord) -> VideoEvaluation: ...
