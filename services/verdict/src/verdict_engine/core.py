"""Verdict decision flow (Project.pdf Figure 4). Gates first, then score, confidence, thresholds,
then the sensitivity check."""

from __future__ import annotations

from verdict_engine.config import EngineConfig
from verdict_engine.models import (
    DIMENSION_ORDER,
    Dimension,
    DimensionScore,
    EvaluationRequest,
    Stability,
    Verdict,
    VerdictResult,
    WhatIfOverrides,
)
from verdict_engine.rules import (
    apply_objections,
    check_gates,
    classify,
    floor_breaches,
    ge,
    overall_confidence,
    weakest_dimension,
    weighted_score,
)
from verdict_engine.sensitivity import run_sensitivity


def apply_overrides(req: EvaluationRequest, overrides: WhatIfOverrides) -> EvaluationRequest:
    """Return a copy of `req` with the what-if edits applied (original is untouched)."""
    new_scores: list[DimensionScore] = []
    for item in req.scores:
        if item.dimension in overrides.score_overrides:
            new_scores.append(
                item.model_copy(update={"score": overrides.score_overrides[item.dimension]})
            )
        else:
            new_scores.append(item)
    update: dict[str, object] = {"scores": new_scores}
    if overrides.estimated_effort_hours is not None:
        update["estimated_effort_hours"] = overrides.estimated_effort_hours
    return req.model_copy(update=update)


def evaluate_core(req: EvaluationRequest, cfg: EngineConfig) -> VerdictResult:
    """Everything except the what-would-make-GO suggestions."""
    weights = cfg.weights[req.profile.goal]
    adjusted = apply_objections(req.scores, req.accepted_objections, cfg)
    by_dim = {s.dimension: s for s in adjusted}
    ordered = [by_dim[d] for d in DIMENSION_ORDER]
    gates = check_gates(req, by_dim, cfg)
    thresholds = cfg.thresholds

    unsupported = [s.dimension for s in ordered if not s.supported]
    numeric: dict[Dimension, float] = {}
    confidences: dict[Dimension, float] = {}
    score: float | None = None
    confidence: float | None = None
    if not unsupported:
        for item in ordered:
            assert item.score is not None  # guaranteed by `supported`
            numeric[item.dimension] = item.score
            confidences[item.dimension] = item.confidence
        score = weighted_score(weights, numeric)
        confidence = overall_confidence(
            [confidences[d] for d in DIMENSION_ORDER], req.n_sources, cfg.confidence_source_cap
        )

    reasons: list[str] = []
    stability = Stability.NOT_APPLICABLE
    sensitivity = None
    weakest: Dimension | None = weakest_dimension(numeric, weights) if numeric else None

    # Hard gates decide first, in this order, whatever the score.
    if gates.evidence.status == "fail":
        verdict = Verdict.INSUFFICIENT_EVIDENCE
        reasons.append("Evidence gate failed: " + gates.evidence.detail)
    elif gates.feasibility.status == "fail":
        verdict = Verdict.NO_GO
        reasons.append("Feasibility gate failed: " + gates.feasibility.detail)
    elif gates.risk.status == "fail":
        verdict = Verdict.NO_GO
        reasons.append("Risk gate failed: " + gates.risk.detail)
    elif gates.duplicate.status == "fail":
        verdict = Verdict.NO_GO
        reasons.append("Duplicate gate failed: " + gates.duplicate.detail)
    elif unsupported or score is None or confidence is None:
        verdict = Verdict.INSUFFICIENT_EVIDENCE
        names = ", ".join(d.value for d in unsupported)
        reasons.append(f"Scorer(s) abstained or cited no evidence: {names}. Not guessing.")
    elif not ge(confidence, cfg.min_confidence):
        verdict = Verdict.INSUFFICIENT_EVIDENCE
        reasons.append(
            f"Overall confidence {confidence:g} is below the minimum {cfg.min_confidence:g}. "
            "Not guessing."
        )
    else:
        verdict = classify(score, numeric, thresholds)
        if verdict == Verdict.GO:
            reasons.append(
                f"Score {score:g} >= T_go {thresholds.T_go:g} and no first-five dimension "
                f"below the floor {thresholds.floor:g}."
            )
        elif verdict == Verdict.PIVOT:
            breaches = floor_breaches(numeric, thresholds.floor)
            if breaches:
                names = ", ".join(d.value for d in breaches)
                reasons.append(f"Floor breach ({thresholds.floor:g}) on: {names}.")
            else:
                reasons.append(
                    f"Score {score:g} is between T_no {thresholds.T_no:g} and "
                    f"T_go {thresholds.T_go:g}."
                )
            assert weakest is not None
            reasons.append(f"Weakest dimension: {weakest.value}.")
        else:
            reasons.append(f"Score {score:g} is below T_no {thresholds.T_no:g}.")

        sensitivity = run_sensitivity(weights, numeric, confidences, verdict, thresholds, cfg)
        stability = Stability.BORDERLINE if sensitivity.flipped else Stability.STABLE
        if sensitivity.flipped:
            flips = "; ".join(f"{r.description} -> {r.verdict.value}" for r in sensitivity.flips)
            reasons.append(f"BORDERLINE: the verdict flips under: {flips}.")

    return VerdictResult(
        idea_id=req.idea_id,
        version=req.version,
        run_id=req.run_id,
        verdict=verdict,
        stability=stability,
        score=score,
        confidence=confidence,
        gates=gates,
        weights=dict(weights),
        thresholds={
            "T_go": thresholds.T_go,
            "T_no": thresholds.T_no,
            "floor": thresholds.floor,
        },
        scores=ordered,
        weakest_dimension=weakest,
        reasons=reasons,
        what_would_make_go=[],
        sensitivity=sensitivity,
        versions={
            **req.versions,
            "engine": cfg.engine_version,
            "profile_weights": cfg.profile_weights_version,
        },
    )
