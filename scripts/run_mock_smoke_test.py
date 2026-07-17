"""Run the complete Milestone 1 chain inside a ComfyUI Python environment."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, default=Path("output/ai-fashion-studio-smoke"))
    parser.add_argument("--run-id", default="milestone1-smoke")
    args = parser.parse_args()
    os.environ["AIFS_PROVIDER_MODE"] = "mock"
    os.environ["AIFS_OUTPUT_ROOT"] = str(args.output_root)

    import torch

    from ai_fashion_studio.nodes.mock_workflow import (
        AFSAnalyzeProductMock,
        AFSEvaluateImageCandidatesMock,
        AFSEvaluateVideoMock,
        AFSExportRun,
        AFSImageToVideoMock,
        AFSLoadProductAssets,
        AFSRankCandidates,
        AFSVirtualTryOnCandidatesMock,
    )

    product = torch.zeros((1, 160, 120, 3), dtype=torch.float32)
    product[:, :, :, :] = torch.tensor([0.05, 0.05, 0.07])
    product[:, 35:125, 30:90, :] = torch.tensor([0.15, 0.18, 0.25])
    model = torch.linspace(0.2, 0.8, 200).view(1, 200, 1, 1).expand(1, 200, 140, 3).clone()

    loaded = AFSLoadProductAssets.execute(
        product,
        model,
        "Black cropped jacket",
        "Black cropped jacket with long sleeves, six buttons, and a left chest logo.",
        args.run_id,
    )
    product_image, model_image, bundle = loaded[0], loaded[1], loaded[2]
    analyzed = AFSAnalyzeProductMock.execute(bundle)
    specification = analyzed[0]
    generated = AFSVirtualTryOnCandidatesMock.execute(
        product_image, model_image, bundle, specification, 3, 42
    )
    candidate_images, candidate_set = generated[0], generated[1]
    evaluated = AFSEvaluateImageCandidatesMock.execute(candidate_images, candidate_set)
    evaluations = evaluated[0]
    ranked = AFSRankCandidates.execute(candidate_images, candidate_set, evaluations)
    selected_image, ranking = ranked[0], ranked[1]
    animated = AFSImageToVideoMock.execute(selected_image, ranking, 2, 8)
    video, video_record = animated[0], animated[1]
    video_checked = AFSEvaluateVideoMock.execute(video, video_record)
    video_evaluation = video_checked[0]
    exported = AFSExportRun.execute(
        product_image,
        model_image,
        candidate_images,
        selected_image,
        video,
        bundle,
        specification,
        candidate_set,
        evaluations,
        ranking,
        video_record,
        video_evaluation,
    )

    manifest_path = Path(exported[0])
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["status"] == "completed"
    assert manifest["ranking"]["selected_candidate_id"] == ranking.selected_candidate_id
    assert (manifest_path.parent / "final" / "fashion-video.mp4").stat().st_size > 0
    print(manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
