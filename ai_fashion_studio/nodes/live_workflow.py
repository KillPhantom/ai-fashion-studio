"""Milestone 2 nodes for provider-backed analysis, QA, and scene editing.

These nodes mirror the mock slice but route through the provider registry,
so a workflow can pick ``mock`` (free) or ``openai`` (paid) per stage. The
mock nodes remain untouched so the zero-cost workflow keeps working.
"""

from __future__ import annotations

import json

from comfy_api.v0_0_2 import io, ui

from ..providers import ProviderRegistry
from .io_types import (
    CANDIDATE_SET,
    EVALUATION_SET,
    PRODUCT_BUNDLE,
    PRODUCT_SPEC,
    RANKING_RESULT,
    SCENE_EDIT_RECORD,
)

_ANALYSIS_PROVIDERS = ["openai", "mock"]
_EVALUATION_PROVIDERS = ["openai", "mock"]
_EDIT_PROVIDERS = ["openai"]


def _json(payload) -> str:
    return json.dumps(payload, indent=2, sort_keys=True)


class AFSAnalyzeProduct(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_AnalyzeProduct",
            display_name="Analyze Product",
            category="AI Fashion Studio/Analysis",
            description="Analyzes the product image and text into a structured specification.",
            inputs=[
                io.Image.Input("product_front"),
                PRODUCT_BUNDLE.Input("product_bundle"),
                io.Combo.Input(
                    "provider", options=_ANALYSIS_PROVIDERS, default="openai"
                ),
            ],
            outputs=[
                PRODUCT_SPEC.Output(display_name="product_specification"),
                io.String.Output(display_name="specification_json"),
            ],
        )

    @classmethod
    def execute(cls, product_front, product_bundle, provider) -> io.NodeOutput:
        specification = ProviderRegistry.create(provider).analyze(
            product_bundle, product_front
        )
        return io.NodeOutput(specification, _json(specification.to_dict()))


class AFSEvaluateImageCandidates(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_EvaluateImageCandidates",
            display_name="Evaluate Image Candidates",
            category="AI Fashion Studio/Analysis",
            description="Scores candidates against the product specification.",
            inputs=[
                io.Image.Input("candidate_images"),
                CANDIDATE_SET.Input("candidate_set"),
                PRODUCT_SPEC.Input("product_specification"),
                io.Combo.Input(
                    "provider", options=_EVALUATION_PROVIDERS, default="openai"
                ),
            ],
            outputs=[
                EVALUATION_SET.Output(display_name="evaluations"),
                io.String.Output(display_name="evaluation_json"),
            ],
        )

    @classmethod
    def execute(
        cls, candidate_images, candidate_set, product_specification, provider
    ) -> io.NodeOutput:
        evaluations = ProviderRegistry.create(provider).evaluate_candidates(
            candidate_images, candidate_set, product_specification
        )
        return io.NodeOutput(evaluations, _json(evaluations.to_dict()))


class AFSSceneEdit(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_SceneEdit",
            display_name="Creative Scene Edit",
            category="AI Fashion Studio/Analysis",
            description="Applies a creative scene edit while preserving garment details.",
            inputs=[
                io.Image.Input("selected_image"),
                PRODUCT_SPEC.Input("product_specification"),
                RANKING_RESULT.Input("ranking"),
                io.String.Input(
                    "instruction",
                    default="Place the model in a softly lit minimalist studio.",
                    multiline=True,
                ),
                io.Combo.Input("provider", options=_EDIT_PROVIDERS, default="openai"),
            ],
            outputs=[
                io.Image.Output(display_name="edited_image"),
                SCENE_EDIT_RECORD.Output(display_name="scene_edit"),
                io.String.Output(display_name="scene_edit_json"),
            ],
        )

    @classmethod
    def execute(
        cls, selected_image, product_specification, ranking, instruction, provider
    ) -> io.NodeOutput:
        edited_image, record = ProviderRegistry.create(provider).edit_scene(
            selected_image,
            instruction=instruction,
            specification=product_specification,
            ranking=ranking,
        )
        return io.NodeOutput(
            edited_image,
            record,
            _json(record.to_dict()),
            ui=ui.PreviewImage(edited_image, cls=cls),
        )


MILESTONE_TWO_NODES = [
    AFSAnalyzeProduct,
    AFSEvaluateImageCandidates,
    AFSSceneEdit,
]
