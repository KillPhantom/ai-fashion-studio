"""Deterministic candidate ranking."""

from __future__ import annotations

from ..models import CandidateSet, EvaluationSet, RankingResult


def rank_candidates(
    candidate_set: CandidateSet, evaluations: EvaluationSet
) -> RankingResult:
    if candidate_set.run_id != evaluations.run_id:
        raise ValueError("candidate and evaluation run IDs do not match")
    if not candidate_set.candidates:
        raise ValueError("at least one candidate is required")

    evaluation_by_id = {
        evaluation.candidate_id: evaluation
        for evaluation in evaluations.evaluations
    }
    missing = [
        candidate.candidate_id
        for candidate in candidate_set.candidates
        if candidate.candidate_id not in evaluation_by_id
    ]
    if missing:
        raise ValueError(f"missing evaluations for: {', '.join(missing)}")

    ordered = sorted(
        candidate_set.candidates,
        key=lambda candidate: (
            -evaluation_by_id[candidate.candidate_id].final_score,
            candidate.index,
            candidate.candidate_id,
        ),
    )
    selected = ordered[0]
    return RankingResult(
        run_id=candidate_set.run_id,
        selected_candidate_id=selected.candidate_id,
        selected_index=selected.index,
        selected_score=evaluation_by_id[selected.candidate_id].final_score,
        ordered_candidate_ids=tuple(item.candidate_id for item in ordered),
    )
