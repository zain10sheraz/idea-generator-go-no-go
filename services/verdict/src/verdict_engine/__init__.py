"""M11 Verdict Engine: deterministic, LLM-free turning of six scores into a verdict."""

from verdict_engine.config import EngineConfig, load_config
from verdict_engine.engine import evaluate
from verdict_engine.models import (
    Dimension,
    EvaluationRequest,
    Goal,
    Verdict,
    VerdictResult,
)

__all__ = [
    "Dimension",
    "EngineConfig",
    "EvaluationRequest",
    "Goal",
    "Verdict",
    "VerdictResult",
    "evaluate",
    "load_config",
]
