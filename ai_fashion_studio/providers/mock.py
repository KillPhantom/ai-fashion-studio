"""Deterministic zero-cost provider used by the Milestone 1 workflow."""

from __future__ import annotations

import hashlib
import re
from typing import Any

from ..models import (
    CandidateRecord,
    CandidateSet,
    EvaluationSet,
    ImageEvaluation,
    ProductAssetBundle,
    ProductSpecification,
    RankingResult,
    VideoEvaluation,
    VideoRecord,
)
from .registry import ProviderRegistry


def _stable_int(value: str) -> int:
    return int(hashlib.sha256(value.encode("utf-8")).hexdigest()[:8], 16)


class MockFashionProvider:
    name = "mock"
    model = "mock-fashion-v1"

    def analyze(
        self, bundle: ProductAssetBundle, product_image: Any = None
    ) -> ProductSpecification:
        text = f"{bundle.product_name} {bundle.product_description}".lower()
        category = next(
            (item for item in ("jacket", "dress", "shirt", "pants", "skirt", "top") if item in text),
            "garment",
        )
        color = next(
            (item for item in ("black", "white", "red", "blue", "green", "beige", "pink") if item in text),
            "unspecified",
        )
        fit = next(
            (item for item in ("cropped", "oversized", "slim", "relaxed", "fitted") if item in text),
            "unspecified",
        )
        sleeve = "long" if "long sleeve" in text else "short" if "short sleeve" in text else "unspecified"
        must_preserve = [f"{color} primary color"] if color != "unspecified" else ["source product color"]
        if "logo" in text:
            must_preserve.append("logo placement and orientation")
        button_match = re.search(r"(\d+)\s+buttons?", text)
        if button_match:
            must_preserve.append(f"{button_match.group(1)} buttons")
        return ProductSpecification(
            category=category,
            primary_color=color,
            fit=fit,
            sleeve=sleeve,
            must_preserve=tuple(must_preserve),
            forbidden_changes=(
                "do not mirror logos or text",
                "do not add garment structures",
                "do not change the product color",
            ),
        )

    def generate_candidates(
        self,
        product_image: Any,
        model_image: Any,
        specification: ProductSpecification,
        *,
        count: int,
        seed: int,
        run_id: str,
    ) -> tuple[Any, CandidateSet]:
        import torch
        import torch.nn.functional as functional

        if not 1 <= count <= 4:
            raise ValueError("candidate count must be between 1 and 4")
        base = model_image[:1].detach().clone().clamp(0.0, 1.0)
        height, width = base.shape[1:3]
        product = product_image[:1].permute(0, 3, 1, 2)
        resized = functional.interpolate(
            product, size=(height, width), mode="bilinear", align_corners=False
        ).permute(0, 2, 3, 1).clamp(0.0, 1.0)

        outputs = []
        records = []
        for index in range(count):
            alpha = 0.24 + 0.04 * index
            brightness = (index - (count - 1) / 2) * 0.025
            candidate = ((1.0 - alpha) * base + alpha * resized + brightness).clamp(0.0, 1.0)
            outputs.append(candidate)
            records.append(
                CandidateRecord(
                    candidate_id=f"{run_id}-candidate-{index + 1}",
                    provider=self.name,
                    model=self.model,
                    seed=seed + index,
                    index=index,
                    latency_ms=5 + index,
                )
            )
        return torch.cat(outputs, dim=0), CandidateSet(run_id, tuple(records))

    def evaluate_candidates(
        self,
        candidates: Any,
        candidate_set: CandidateSet,
        specification: ProductSpecification | None = None,
    ) -> EvaluationSet:
        evaluations = []
        for record in candidate_set.candidates:
            base = 70 + (_stable_int(record.candidate_id) % 19)
            fidelity = min(98, base + (4 if record.index == 1 else 0))
            anatomy = min(97, 78 + (_stable_int(record.candidate_id + "a") % 15))
            identity = min(97, 80 + (_stable_int(record.candidate_id + "i") % 13))
            aesthetic = min(96, 74 + (_stable_int(record.candidate_id + "e") % 18))
            technical = min(98, 82 + (_stable_int(record.candidate_id + "t") % 12))
            issues = () if fidelity >= 82 else ("mock: inspect garment details",)
            evaluations.append(
                ImageEvaluation(
                    candidate_id=record.candidate_id,
                    garment_fidelity=float(fidelity),
                    anatomy_quality=float(anatomy),
                    model_identity=float(identity),
                    aesthetic_quality=float(aesthetic),
                    technical_image_quality=float(technical),
                    issues=issues,
                    decision="pass" if fidelity >= 82 else "manual_review",
                )
            )
        return EvaluationSet(candidate_set.run_id, tuple(evaluations))

    def animate(
        self,
        selected_image: Any,
        ranking: RankingResult,
        *,
        duration_seconds: int,
        fps: int,
    ) -> tuple[Any, VideoRecord]:
        import torch

        if not 1 <= duration_seconds <= 10:
            raise ValueError("duration must be between 1 and 10 seconds")
        if not 1 <= fps <= 30:
            raise ValueError("fps must be between 1 and 30")
        frame_count = duration_seconds * fps
        base = selected_image[:1].detach().clone().clamp(0.0, 1.0)
        frames = []
        for index in range(frame_count):
            phase = index / max(frame_count - 1, 1)
            shift = round(3 * (2 * phase - 1))
            brightness = 0.015 * (1.0 - abs(2 * phase - 1))
            frames.append((torch.roll(base, shifts=shift, dims=2) + brightness).clamp(0.0, 1.0))
        video_id = f"{ranking.run_id}-video-1"
        return torch.cat(frames, dim=0), VideoRecord(
            run_id=ranking.run_id,
            video_id=video_id,
            source_candidate_id=ranking.selected_candidate_id,
            provider=self.name,
            model="mock-motion-v1",
            duration_seconds=duration_seconds,
            fps=fps,
            frame_count=frame_count,
        )

    def evaluate_video(self, video: VideoRecord) -> VideoEvaluation:
        return VideoEvaluation(
            video_id=video.video_id,
            product_color_stability=94.0,
            garment_structure_stability=92.0,
            face_identity_stability=95.0,
            anatomy_quality=93.0,
            temporal_flicker=96.0,
            issues=(),
            decision="pass",
        )


ProviderRegistry.register("mock", MockFashionProvider)
