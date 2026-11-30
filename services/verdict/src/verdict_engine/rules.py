"""Pure rule functions. No I/O, no randomness, no model calls."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from verdict_engine.config import EngineConfig, Thresholds
from verdict_engine.models import (
    DIMENSION_ORDER,
    FLOOR_DIMENSIONS,
    AcceptedObjection,
    Dimension,
    DimensionScore,
    EvaluationRequest,
    GateResult,
    Gates,
    Verdict,
)

EPS = 1e-9  # absorbs float noise so that exactly-on-threshold values behave predictably


def ge(a: float, b: float) -> bool:
    return a >= b - EPS


def lt(a: float, b: float) -> bool:
    return a < b - EPS


def weighted_score(weights: Mapping[Dimension, float], scores: Mapping[Dimension, float]) -> float:
    """Sum of weight x score (weights sum to 100, scores 0-5), scaled to 0-100."""
    total = sum(weights[d] * scores[d] for d in DIMENSION_ORDER)
    return round(total / 5, 9)


def overall_confidence(confidences: Sequence[float], n_sources: int, source_cap: int) -> float:
    """0.7 x mean dimension confidence + 0.3 x min(1, sources / cap)."""
    mean = sum(confidences) / len(confidences)
    return round(0.7 * mean + 0.3 * min(1.0, n_sources / source_cap), 9)


def floor_breaches(scores: Mapping[Dimension, float], floor: float) -> list[Dimension]:
    return [d for d in FLOOR_DIMENSIONS if lt(scores[d], floor)]


def classify(
    score: float, scores: Mapping[Dimension, float], thresholds: Thresholds
) -> Verdict:
    """GO needs score >= T_go and no floor breach; else PIVOT if score >= T_no; else NO-GO."""
    if ge(score, thresholds.T_go) and not floor_breaches(scores, thresholds.floor):
        return Verdict.GO
    if ge(score, thresholds.T_no):
        return Verdict.PIVOT
    return Verdict.NO_GO


def weakest_dimension(
    scores: Mapping[Dimension, float], weights: Mapping[Dimension, float]
) -> Dimension:
    """Lowest score; ties go to the heavier weight, then to the canonical dimension order."""
    return min(DIMENSION_ORDER, key=lambda d: (scores[d], -weights[d], DIMENSION_ORDER.index(d)))


def apply_objections(
    scores: Sequence[DimensionScore],
    objections: Sequence[AcceptedObjection],
    cfg: EngineConfig,
) -> list[DimensionScore]:
    """Each accepted (evidence-backed) objection lowers the matching score by 0.5 (max 1.0 per
    dimension) and its confidence by 0.1. Objections without evidence ids are discarded."""
    adjusted: list[DimensionScore] = []
    for item in scores:
        count = sum(1 for o in objections if o.dimension == item.dimension and o.evidence_ids)
        if count == 0 or item.score is None:
            adjusted.append(item)
            continue
        drop = min(cfg.objection_max_score_penalty, count * cfg.objection_score_penalty)
        adjusted.append(
            item.model_copy(
                update={
                    "score": round(max(0.0, item.score - drop), 9),
                    "confidence": round(
                        max(0.0, item.confidence - count * cfg.objection_confidence_penalty), 9
                    ),
                }
            )
        )
    return adjusted


def check_gates(
    req: EvaluationRequest, scores: Mapping[Dimension, DimensionScore], cfg: EngineConfig
) -> Gates:
    """Evaluate all four hard gates (the engine applies them in order: evidence, feasibility,
    risk, duplicate)."""
    if req.n_sources >= cfg.min_sources and req.n_platforms >= cfg.min_platforms:
        evidence = GateResult(status="pass")
    else:
        evidence = GateResult(
            status="fail",
            detail=(
                f"{req.n_sources} source(s) on {req.n_platforms} platform(s); need at least "
                f"{cfg.min_sources} on {cfg.min_platforms}."
            ),
        )

    available = req.profile.available_hours
    if req.estimated_effort_hours <= available + EPS:
        feasibility = GateResult(status="pass")
    else:
        gap = req.estimated_effort_hours - available
        feasibility = GateResult(
            status="fail",
            detail=(
                f"Estimated effort {req.estimated_effort_hours:g} h exceeds the available "
                f"{available:g} h (gap {gap:g} h)."
            ),
        )

    if not req.risk_blockers:
        risk = GateResult(status="pass")
    else:
        risk = GateResult(status="fail", detail="Blocker(s): " + "; ".join(req.risk_blockers))

    diff = scores[Dimension.DIFFERENTIATION]
    diff_value = diff.score if diff.supported and diff.score is not None else 0.0
    if not req.duplicate_products or ge(diff_value, cfg.duplicate_min_differentiation):
        duplicate = GateResult(status="pass")
    else:
        duplicate = GateResult(
            status="fail",
            detail=(
                "Existing product(s) with the same core features for the same user: "
                + ", ".join(req.duplicate_products)
                + f". Differentiation is {diff_value:g} "
                + f"(needs {cfg.duplicate_min_differentiation:g} or more)."
            ),
        )
    return Gates(evidence=evidence, feasibility=feasibility, risk=risk, duplicate=duplicate)
