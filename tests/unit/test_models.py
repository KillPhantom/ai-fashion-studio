from ai_fashion_studio.models import ImageEvaluation, VideoEvaluation


def test_image_evaluation_uses_garment_first_formula() -> None:
    evaluation = ImageEvaluation(
        candidate_id="candidate-1",
        garment_fidelity=90,
        anatomy_quality=80,
        model_identity=70,
        aesthetic_quality=60,
        technical_image_quality=50,
        issues=(),
        decision="pass",
    )

    assert evaluation.final_score == 78.0


def test_video_evaluation_total_is_stable() -> None:
    evaluation = VideoEvaluation(
        video_id="video-1",
        product_color_stability=90,
        garment_structure_stability=80,
        face_identity_stability=70,
        anatomy_quality=60,
        temporal_flicker=50,
        issues=(),
        decision="manual_review",
    )

    assert evaluation.total_score == 73.0
    assert evaluation.to_dict()["total_score"] == 73.0
