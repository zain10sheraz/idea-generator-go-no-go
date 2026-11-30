"""Sensitivity check: does the verdict survive small changes to the weights and scores?"""

from __future__ import annotations

from collections.abc import Mapping

from verdict_engine.config import EngineConfig, Thresholds
from verdict_engine.models import DIMENSION_ORDER, Dimension, Sensitivity, SensitivityRun, Verdict
from verdict_engine.rules import classify, weighted_score


def perturb_weights(
    weights: Mapping[Dimension, float], target: Dimension, factor: float
) -> dict[Dimension, float]:
    """Multiply one weight by `factor` and share the difference over the others in proportion,
    so the weights still sum to 100."""
    old = weights[target]
    new = min(100.0, old * factor)
    result = dict(weights)
    result[target] = new
    others_total = 100.0 - old
    if others_total <= 0:
        return dict(weights)
    scale = (100.0 - new) / others_total
    for dim in DIMENSION_ORDER:
        if dim != target:
            result[dim] = weights[dim] * scale
    return result


def least_confident(confidences: Mapping[Dimension, float]) -> Dimension:
    return min(DIMENSION_ORDER, key=lambda d: (confidences[d], DIMENSION_ORDER.index(d)))


def run_sensitivity(
    weights: Mapping[Dimension, float],
    scores: Mapping[Dimension, float],
    confidences: Mapping[Dimension, float],
    base_verdict: Verdict,
    thresholds: Thresholds,
    cfg: EngineConfig,
) -> Sensitivity:
    """Recompute the verdict with each weight +/- 20% (12 runs) and the least confident score
    +/- 1 point (2 runs). Gates and confidence are unaffected by these perturbations."""
    runs: list[SensitivityRun] = []
    pct = round(cfg.weight_perturbation * 100)

    for dim in DIMENSION_ORDER:
        for sign, word in ((1, "up"), (-1, "down")):
            new_weights = perturb_weights(weights, dim, 1 + sign * cfg.weight_perturbation)
            score = weighted_score(new_weights, scores)
            verdict = classify(score, scores, thresholds)
            runs.append(
                SensitivityRun(
                    description=f"{dim.value} weight {'+' if sign > 0 else '-'}{pct}% ({word})",
                    score=score,
                    verdict=verdict,
                    flipped=verdict != base_verdict,
                )
            )

    weakest_evidence = least_confident(confidences)
    for sign in (1, -1):
        moved = dict(scores)
        moved[weakest_evidence] = min(
            5.0, max(0.0, scores[weakest_evidence] + sign * cfg.score_perturbation)
        )
        score = weighted_score(weights, moved)
        verdict = classify(score, moved, thresholds)
        runs.append(
            SensitivityRun(
                description=(
                    f"least confident score ({weakest_evidence.value}) "
                    f"{'+' if sign > 0 else '-'}{cfg.score_perturbation:g}"
                ),
                score=score,
                verdict=verdict,
                flipped=verdict != base_verdict,
            )
        )

    flips = [r for r in runs if r.flipped]
    return Sensitivity(runs=len(runs), flipped=len(flips), flips=flips)
