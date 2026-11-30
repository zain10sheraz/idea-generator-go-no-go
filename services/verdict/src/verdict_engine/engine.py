"""Public entry point of the Verdict Engine."""

from __future__ import annotations

from verdict_engine.config import EngineConfig
from verdict_engine.core import evaluate_core
from verdict_engine.models import EvaluationRequest, VerdictResult
from verdict_engine.whatif import suggest


def evaluate(req: EvaluationRequest, cfg: EngineConfig) -> VerdictResult:
    """Turn six scored dimensions plus profile facts into a verdict.

    Deterministic: the same request and config always give the same result. No model is called.
    """
    result = evaluate_core(req, cfg)
    result.what_would_make_go = suggest(req, cfg, result)
    return result
