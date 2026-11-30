"""Test factories for the Verdict Engine."""

from __future__ import annotations

from collections.abc import Mapping

from verdict_engine.models import (
    DIMENSION_ORDER,
    AcceptedObjection,
    Dimension,
    DimensionScore,
    EvaluationRequest,
    Goal,
    Profile,
)

# Project.pdf 5.4 worked example (goal: portfolio).
WORKED_EXAMPLE: dict[Dimension, float] = {
    Dimension.DEMAND_PAIN: 3.5,
    Dimension.COMPETITION: 2.0,
    Dimension.DIFFERENTIATION: 3.0,
    Dimension.FEASIBILITY: 4.0,
    Dimension.RISK: 3.5,
    Dimension.LEARNING: 4.5,
}


def make_request(
    scores: Mapping[Dimension, float | None] | None = None,
    *,
    goal: Goal = Goal.PORTFOLIO,
    confidence: float | Mapping[Dimension, float] = 0.8,
    hours_per_week: float = 10,
    weeks: float = 12,
    effort: float = 100,
    n_sources: int = 5,
    n_platforms: int = 2,
    blockers: list[str] | None = None,
    duplicates: list[str] | None = None,
    objections: list[AcceptedObjection] | None = None,
    evidence: Mapping[Dimension, list[str]] | None = None,
) -> EvaluationRequest:
    values = dict(WORKED_EXAMPLE if scores is None else scores)
    items: list[DimensionScore] = []
    for dim in DIMENSION_ORDER:
        conf = confidence if isinstance(confidence, float | int) else confidence[dim]
        ids = ["card_1#c0"] if evidence is None else evidence.get(dim, ["card_1#c0"])
        items.append(
            DimensionScore(
                dimension=dim,
                score=values.get(dim, 3.0),
                confidence=float(conf),
                evidence_ids=ids,
            )
        )
    return EvaluationRequest(
        idea_id="idea_t",
        profile=Profile(goal=goal, hours_per_week=hours_per_week, weeks_available=weeks),
        scores=items,
        n_sources=n_sources,
        n_platforms=n_platforms,
        estimated_effort_hours=effort,
        risk_blockers=blockers or [],
        duplicate_products=duplicates or [],
        accepted_objections=objections or [],
    )


def uniform(value: float) -> dict[Dimension, float]:
    return {d: value for d in DIMENSION_ORDER}
