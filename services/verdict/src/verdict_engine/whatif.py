"""What would make this GO: the smallest change that changes the verdict.

Definition used (documented because the PDF does not fix one):
- Target: if the verdict is not GO, reach GO. If it is GO but BORDERLINE, reach GO and STABLE.
- Candidate changes: raise ONE dimension's score on a grid of `whatif_step` points (default 0.5),
  optionally combined with the repairable gate fixes (cut scope to the available hours; raise
  Differentiation to the duplicate-gate minimum).
- "Smallest" = least total score increase; the gate fix alone counts as 0.
- Evidence and Risk gate failures, abstentions and low confidence cannot be repaired by editing
  numbers, so they yield no suggestions (the card explains what is missing instead).
Every candidate is verified by re-running the full engine.
"""

from __future__ import annotations

from verdict_engine.config import EngineConfig
from verdict_engine.core import apply_overrides, evaluate_core
from verdict_engine.models import (
    DIMENSION_ORDER,
    Dimension,
    EvaluationRequest,
    Stability,
    Verdict,
    VerdictResult,
    WhatIfOption,
    WhatIfOverrides,
)


def _raw_score(req: EvaluationRequest, dim: Dimension) -> float | None:
    for item in req.scores:
        if item.dimension == dim:
            return item.score
    return None


def suggest(req: EvaluationRequest, cfg: EngineConfig, base: VerdictResult) -> list[WhatIfOption]:
    if base.verdict == Verdict.GO and base.stability == Stability.STABLE:
        return []
    if base.gates.evidence.status == "fail" or base.gates.risk.status == "fail":
        return []
    if base.score is None:  # abstained scores: nothing numeric to improve
        return []
    if base.verdict == Verdict.INSUFFICIENT_EVIDENCE:  # low overall confidence
        return []

    def reaches_target(result: VerdictResult) -> bool:
        if result.verdict != Verdict.GO:
            return False
        return base.verdict != Verdict.GO or result.stability == Stability.STABLE

    fix = WhatIfOverrides()
    fix_text: list[str] = []
    if base.gates.feasibility.status == "fail":
        available = req.profile.available_hours
        fix.estimated_effort_hours = available
        fix_text.append(
            f"Reduce scope to at most {available:g} h (estimated effort is "
            f"{req.estimated_effort_hours:g} h)"
        )
    if base.gates.duplicate.status == "fail":
        needed = cfg.duplicate_min_differentiation
        fix.score_overrides[Dimension.DIFFERENTIATION] = needed
        fix_text.append(
            f"Differentiate from the existing product(s) (Differentiation >= {needed:g})"
        )

    fixed_req = apply_overrides(req, fix)
    options: list[WhatIfOption] = []
    prefix = "; ".join(fix_text)

    fixed_result = evaluate_core(fixed_req, cfg)
    if fix_text and reaches_target(fixed_result):
        options.append(
            WhatIfOption(
                change=prefix,
                delta=0.0,
                new_score=fixed_result.score,
                new_verdict=fixed_result.verdict,
                new_stability=fixed_result.stability,
                overrides=fix,
            )
        )

    if not (fix_text and reaches_target(fixed_result)):
        for dim in DIMENSION_ORDER:
            current = _raw_score(fixed_req, dim)
            if current is None:
                continue
            step = 1
            while current + step * cfg.whatif_step <= 5 + 1e-9:
                new_value = round(current + step * cfg.whatif_step, 9)
                overrides = fix.model_copy(deep=True)
                overrides.score_overrides[dim] = new_value
                trial = evaluate_core(apply_overrides(req, overrides), cfg)
                if reaches_target(trial):
                    text = f"Raise {dim.value} from {current:g} to {new_value:g}"
                    options.append(
                        WhatIfOption(
                            change=f"{prefix}; {text}" if prefix else text,
                            dimension=dim,
                            delta=round(new_value - current, 9),
                            new_score=trial.score,
                            new_verdict=trial.verdict,
                            new_stability=trial.stability,
                            overrides=overrides,
                        )
                    )
                    break
                step += 1

    options.sort(key=lambda o: (o.delta, DIMENSION_ORDER.index(o.dimension) if o.dimension else -1))
    return options[: cfg.whatif_max_options]
