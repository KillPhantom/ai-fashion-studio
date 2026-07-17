"""Milestone 1 nodes for the zero-cost end-to-end workflow."""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import hashlib
import json
import uuid

from comfy_api.v0_0_2 import InputImpl, Types, io, ui

from ..config import Settings
from ..models import AssetRef, ProductAssetBundle, RunManifest
from ..providers import ProviderRegistry
from ..services.assets import LocalAssetStore, tensor_sha256, validate_run_id
from ..services.media import save_image_tensor, save_video
from ..services.scoring import rank_candidates
from .io_types import (
    CANDIDATE_SET,
    EVALUATION_SET,
    PRODUCT_BUNDLE,
    PRODUCT_SPEC,
    RANKING_RESULT,
    VIDEO_EVALUATION,
    VIDEO_RECORD,
)


def _json(payload) -> str:
    return json.dumps(payload, indent=2, sort_keys=True)


class AFSLoadProductAssets(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_LoadProductAssets",
            display_name="Load Product Assets",
            category="AI Fashion Studio/Mock MVP",
            description="Validates product/model images and creates a versioned run bundle.",
            inputs=[
                io.Image.Input("product_front"),
                io.Image.Input("model_reference"),
                io.String.Input("product_name", default="Black cropped jacket"),
                io.String.Input(
                    "product_description",
                    default="Black cropped jacket with long sleeves, six buttons, and a left chest logo.",
                    multiline=True,
                ),
                io.String.Input("run_id", default=""),
            ],
            outputs=[
                io.Image.Output(display_name="product_front"),
                io.Image.Output(display_name="model_reference"),
                PRODUCT_BUNDLE.Output(display_name="product_bundle"),
                io.String.Output(display_name="bundle_json"),
            ],
        )

    @classmethod
    def execute(
        cls, product_front, model_reference, product_name, product_description, run_id
    ) -> io.NodeOutput:
        if product_front.ndim != 4 or product_front.shape[-1] != 3:
            raise ValueError("product_front must be a ComfyUI RGB IMAGE tensor")
        if model_reference.ndim != 4 or model_reference.shape[-1] != 3:
            raise ValueError("model_reference must be a ComfyUI RGB IMAGE tensor")
        effective_run_id = validate_run_id(run_id) if run_id.strip() else f"afs-{uuid.uuid4().hex[:12]}"
        bundle = ProductAssetBundle(
            run_id=effective_run_id,
            product_name=product_name.strip() or "Untitled product",
            product_description=product_description.strip(),
            front=AssetRef(
                asset_id=f"{effective_run_id}-product-front",
                kind="product_front",
                sha256=tensor_sha256(product_front[:1]),
            ),
            model_reference=AssetRef(
                asset_id=f"{effective_run_id}-model-reference",
                kind="model_reference",
                sha256=tensor_sha256(model_reference[:1]),
            ),
        )
        return io.NodeOutput(
            product_front[:1],
            model_reference[:1],
            bundle,
            _json(bundle.to_dict()),
            ui=ui.PreviewImage(product_front[:1], cls=cls),
        )


class AFSAnalyzeProductMock(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_AnalyzeProductMock",
            display_name="Analyze Product (Mock)",
            category="AI Fashion Studio/Mock MVP",
            description="Creates a deterministic product specification without an API call.",
            inputs=[PRODUCT_BUNDLE.Input("product_bundle")],
            outputs=[
                PRODUCT_SPEC.Output(display_name="product_specification"),
                io.String.Output(display_name="specification_json"),
            ],
        )

    @classmethod
    def execute(cls, product_bundle) -> io.NodeOutput:
        specification = ProviderRegistry.create("mock").analyze(product_bundle)
        return io.NodeOutput(specification, _json(specification.to_dict()))


class AFSVirtualTryOnCandidatesMock(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_VirtualTryOnCandidatesMock",
            display_name="Virtual Try-On Candidates (Mock)",
            category="AI Fashion Studio/Mock MVP",
            description="Generates deterministic on-model candidate tensors without inference.",
            inputs=[
                io.Image.Input("product_front"),
                io.Image.Input("model_reference"),
                PRODUCT_BUNDLE.Input("product_bundle"),
                PRODUCT_SPEC.Input("product_specification"),
                io.Int.Input("candidate_count", default=3, min=1, max=4, step=1),
                io.Int.Input("seed", default=42, min=0, max=4294967295, step=1),
            ],
            outputs=[
                io.Image.Output(display_name="candidate_images"),
                CANDIDATE_SET.Output(display_name="candidate_set"),
                io.String.Output(display_name="candidate_metadata_json"),
            ],
        )

    @classmethod
    def execute(
        cls,
        product_front,
        model_reference,
        product_bundle,
        product_specification,
        candidate_count,
        seed,
    ) -> io.NodeOutput:
        candidates, candidate_set = ProviderRegistry.create("mock").generate_candidates(
            product_front,
            model_reference,
            product_specification,
            count=candidate_count,
            seed=seed,
            run_id=product_bundle.run_id,
        )
        return io.NodeOutput(
            candidates,
            candidate_set,
            _json(candidate_set.to_dict()),
            ui=ui.PreviewImage(candidates, cls=cls),
        )


class AFSEvaluateImageCandidatesMock(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_EvaluateImageCandidatesMock",
            display_name="Evaluate Image Candidates (Mock)",
            category="AI Fashion Studio/Mock MVP",
            description="Produces deterministic garment-first scores for every candidate.",
            inputs=[
                io.Image.Input("candidate_images"),
                CANDIDATE_SET.Input("candidate_set"),
            ],
            outputs=[
                EVALUATION_SET.Output(display_name="evaluations"),
                io.String.Output(display_name="evaluation_json"),
            ],
        )

    @classmethod
    def execute(cls, candidate_images, candidate_set) -> io.NodeOutput:
        evaluations = ProviderRegistry.create("mock").evaluate_candidates(
            candidate_images, candidate_set
        )
        return io.NodeOutput(evaluations, _json(evaluations.to_dict()))


class AFSRankCandidates(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_RankCandidates",
            display_name="Rank Candidates",
            category="AI Fashion Studio/Mock MVP",
            description="Selects the best candidate using the garment-first scoring formula.",
            inputs=[
                io.Image.Input("candidate_images"),
                CANDIDATE_SET.Input("candidate_set"),
                EVALUATION_SET.Input("evaluations"),
            ],
            outputs=[
                io.Image.Output(display_name="selected_image"),
                RANKING_RESULT.Output(display_name="ranking"),
                io.String.Output(display_name="ranking_json"),
            ],
        )

    @classmethod
    def execute(cls, candidate_images, candidate_set, evaluations) -> io.NodeOutput:
        ranking = rank_candidates(candidate_set, evaluations)
        if ranking.selected_index >= candidate_images.shape[0]:
            raise ValueError("selected candidate index is outside the image batch")
        selected = candidate_images[ranking.selected_index : ranking.selected_index + 1]
        return io.NodeOutput(
            selected,
            ranking,
            _json(ranking.to_dict()),
            ui=ui.PreviewImage(selected, cls=cls),
        )


class AFSImageToVideoMock(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_ImageToVideoMock",
            display_name="Image to Video (Mock)",
            category="AI Fashion Studio/Mock MVP",
            description="Creates native ComfyUI VIDEO output from deterministic mock motion.",
            inputs=[
                io.Image.Input("selected_image"),
                RANKING_RESULT.Input("ranking"),
                io.Int.Input("duration_seconds", default=5, min=1, max=10, step=1),
                io.Int.Input("fps", default=12, min=1, max=30, step=1),
            ],
            outputs=[
                io.Video.Output(display_name="video"),
                VIDEO_RECORD.Output(display_name="video_record"),
                io.String.Output(display_name="video_metadata_json"),
            ],
        )

    @classmethod
    def execute(cls, selected_image, ranking, duration_seconds, fps) -> io.NodeOutput:
        frames, video_record = ProviderRegistry.create("mock").animate(
            selected_image,
            ranking,
            duration_seconds=duration_seconds,
            fps=fps,
        )
        video = InputImpl.VideoFromComponents(
            Types.VideoComponents(images=frames, audio=None, frame_rate=Fraction(fps))
        )
        return io.NodeOutput(video, video_record, _json(video_record.to_dict()))


class AFSEvaluateVideoMock(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_EvaluateVideoMock",
            display_name="Evaluate Video (Mock)",
            category="AI Fashion Studio/Mock MVP",
            description="Produces deterministic video consistency scores.",
            inputs=[
                io.Video.Input("video"),
                VIDEO_RECORD.Input("video_record"),
            ],
            outputs=[
                VIDEO_EVALUATION.Output(display_name="video_evaluation"),
                io.String.Output(display_name="video_evaluation_json"),
            ],
        )

    @classmethod
    def execute(cls, video, video_record) -> io.NodeOutput:
        evaluation = ProviderRegistry.create("mock").evaluate_video(video_record)
        return io.NodeOutput(evaluation, _json(evaluation.to_dict()))


class AFSExportRun(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="AFS_ExportRun",
            display_name="Export Run",
            category="AI Fashion Studio/Mock MVP",
            description="Saves inputs, candidates, selected image, video, and manifest locally.",
            is_output_node=True,
            inputs=[
                io.Image.Input("product_front"),
                io.Image.Input("model_reference"),
                io.Image.Input("candidate_images"),
                io.Image.Input("selected_image"),
                io.Video.Input("video"),
                PRODUCT_BUNDLE.Input("product_bundle"),
                PRODUCT_SPEC.Input("product_specification"),
                CANDIDATE_SET.Input("candidate_set"),
                EVALUATION_SET.Input("evaluations"),
                RANKING_RESULT.Input("ranking"),
                VIDEO_RECORD.Input("video_record"),
                VIDEO_EVALUATION.Input("video_evaluation"),
            ],
            outputs=[io.String.Output(display_name="manifest_path")],
        )

    @classmethod
    def execute(
        cls,
        product_front,
        model_reference,
        candidate_images,
        selected_image,
        video,
        product_bundle,
        product_specification,
        candidate_set,
        evaluations,
        ranking,
        video_record,
        video_evaluation,
    ) -> io.NodeOutput:
        settings = Settings.from_env()
        store = LocalAssetStore(settings.output_root)
        run_directory = store.prepare(product_bundle.run_id)

        product_path = run_directory / "inputs" / "product-front.png"
        model_path = run_directory / "inputs" / "model-reference.png"
        selected_path = run_directory / "final" / "selected-image.png"
        video_path = run_directory / "final" / "fashion-video.mp4"
        save_image_tensor(product_front, product_path)
        save_image_tensor(model_reference, model_path)
        save_image_tensor(selected_image, selected_path)
        for index in range(candidate_images.shape[0]):
            save_image_tensor(
                candidate_images[index : index + 1],
                run_directory / "candidates" / f"candidate-{index + 1}.png",
            )
        save_video(video, video_path)

        output_assets = (
            replace(product_bundle.front, path=str(product_path)),
            replace(product_bundle.model_reference, path=str(model_path)),
            AssetRef(
                asset_id=f"{product_bundle.run_id}-selected-image",
                kind="selected_image",
                sha256=tensor_sha256(selected_image),
                media_type="image/png",
                path=str(selected_path),
            ),
            AssetRef(
                asset_id=video_record.video_id,
                kind="final_video",
                sha256=hashlib.sha256(video_path.read_bytes()).hexdigest(),
                media_type="video/mp4",
                path=str(video_path),
            ),
        )
        manifest = RunManifest(
            run_id=product_bundle.run_id,
            status="completed",
            product_bundle=product_bundle,
            product_specification=product_specification,
            candidate_set=candidate_set,
            evaluations=evaluations,
            ranking=ranking,
            video=video_record,
            video_evaluation=video_evaluation,
            output_assets=output_assets,
        )
        manifest_path = store.write_json_atomic(
            product_bundle.run_id, "manifest.json", manifest.to_dict()
        )
        message = f"AI Fashion Studio mock run complete\n{manifest_path}"
        return io.NodeOutput(str(manifest_path), ui=ui.PreviewText(message))


MILESTONE_ONE_NODES = [
    AFSLoadProductAssets,
    AFSAnalyzeProductMock,
    AFSVirtualTryOnCandidatesMock,
    AFSEvaluateImageCandidatesMock,
    AFSRankCandidates,
    AFSImageToVideoMock,
    AFSEvaluateVideoMock,
    AFSExportRun,
]
