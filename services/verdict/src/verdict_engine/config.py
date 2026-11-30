"""Engine rules. Loaded from YAML so Kubernetes can mount them from a ConfigMap."""

from __future__ import annotations

import os
from pathlib import Path

import yaml
from pydantic import BaseModel, Field, model_validator

from verdict_engine.models import Dimension, Goal

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[4] / "config" / "verdict.yaml"
CONFIG_ENV_VAR = "VERDICT_CONFIG_PATH"


class Thresholds(BaseModel):
    T_go: float
    T_no: float
    floor: float = Field(ge=0, le=5)

    @model_validator(mode="after")
    def _ordered(self) -> Thresholds:
        if not 0 <= self.T_no < self.T_go <= 100:
            raise ValueError("thresholds must satisfy 0 <= T_no < T_go <= 100")
        return self


class EngineConfig(BaseModel):
    engine_version: str
    profile_weights_version: str
    weights: dict[Goal, dict[Dimension, float]]
    thresholds: Thresholds
    min_sources: int = Field(ge=1)
    min_platforms: int = Field(ge=1)
    duplicate_min_differentiation: float = Field(ge=0, le=5)
    min_confidence: float = Field(ge=0, le=1)
    confidence_source_cap: int = Field(ge=1)
    objection_score_penalty: float = Field(ge=0)
    objection_max_score_penalty: float = Field(ge=0)
    objection_confidence_penalty: float = Field(ge=0)
    weight_perturbation: float = Field(gt=0, lt=1)
    score_perturbation: float = Field(ge=0)
    whatif_step: float = Field(gt=0)
    whatif_max_options: int = Field(ge=1)

    @model_validator(mode="after")
    def _weights_valid(self) -> EngineConfig:
        for goal in Goal:
            if goal not in self.weights:
                raise ValueError(f"missing weights for goal {goal.value}")
        for goal, per_dim in self.weights.items():
            missing = [d.value for d in Dimension if d not in per_dim]
            if missing:
                raise ValueError(f"weights for {goal.value} miss dimensions {missing}")
            if any(w < 0 for w in per_dim.values()):
                raise ValueError(f"negative weight in {goal.value}")
            if abs(sum(per_dim.values()) - 100) > 1e-9:
                raise ValueError(f"weights for {goal.value} must sum to 100")
        return self


def load_config(path: str | Path | None = None) -> EngineConfig:
    """Load rules from `path`, else $VERDICT_CONFIG_PATH, else the repo's config/verdict.yaml."""
    chosen = Path(path) if path else Path(os.environ.get(CONFIG_ENV_VAR, DEFAULT_CONFIG_PATH))
    with chosen.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)
    return EngineConfig.model_validate(raw)
