import pytest

from ai_fashion_studio.models import (
    CandidateRecord,
    CandidateSet,
    EvaluationSet,
    ImageEvaluation,
)
from ai_fashion_studio.services.scoring import rank_candidates


def _evaluation(candidate_id: str, score: float) -> ImageEvaluation:
    return ImageEvaluation(
        candidate_id=candidate_id,
        garment_fidelity=score,
        anatomy_quality=score,
        model_identity=score,
        aesthetic_quality=score,
        technical_image_quality=score,
        issues=(),
        decision="pass",
    )


def test_ranking_selects_highest_score_and_preserves_order_metadata() -> None:
    candidates = CandidateSet(
        "run-1",
        (
            CandidateRecord("c1", "mock", "mock-v1", 42, 0),
            CandidateRecord("c2", "mock", "mock-v1", 43, 1),
            CandidateRecord("c3", "mock", "mock-v1", 44, 2),
        ),
    )
    evaluations = EvaluationSet(
        "run-1", (_evaluation("c1", 70), _evaluation("c2", 91), _evaluation("c3", 80))
    )

    ranking = rank_candidates(candidates, evaluations)

    assert ranking.selected_candidate_id == "c2"
    assert ranking.selected_index == 1
    assert ranking.ordered_candidate_ids == ("c2", "c3", "c1")


def test_ranking_rejects_missing_evaluation() -> None:
    candidates = CandidateSet(
        "run-1", (CandidateRecord("c1", "mock", "mock-v1", 42, 0),)
    )

    with pytest.raises(ValueError, match="missing evaluations"):
        rank_candidates(candidates, EvaluationSet("run-1", ()))
