"""Input and output schemas of the Verdict Engine (shapes follow Project_Guide.pdf 2.2 and 2.3)."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Dimension(StrEnum):
    DEMAND_PAIN = "demand_pain"
    COMPETITION = "competition"
    DIFFERENTIATION = "differentiation"
    FEASIBILITY = "feasibility"
    RISK = "risk"
    LEARNING = "learning"


DIMENSION_ORDER: tuple[Dimension, ...] = tuple(Dimension)
# The score floor applies to the first five dimensions only (Project.pdf 5.3).
FLOOR_DIMENSIONS: tuple[Dimension, ...] = DIMENSION_ORDER[:5]


class Goal(StrEnum):
    STARTUP = "startup"
    PORTFOLIO = "portfolio"
    COURSE_PROJECT = "course_project"


class Verdict(StrEnum):
    GO = "GO"
    PIVOT = "PIVOT"
    NO_GO = "NO-GO"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class Stability(StrEnum):
    STABLE = "STABLE"
    BORDERLINE = "BORDERLINE"
    # Sensitivity is only computed for scored verdicts; gate failures and abstentions have none.
    NOT_APPLICABLE = "NOT_APPLICABLE"


class DimensionScore(BaseModel):
    """One scorer output. `score=None` means the scorer abstained."""

    dimension: Dimension
    score: float | None = Field(default=None, ge=0, le=5)
    confidence: float = Field(default=0.0, ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list)
    features: dict[str, float | int | str] = Field(default_factory=dict)
    reason: str = ""
    rubric_version: str = ""
    model: str = ""

    @property
    def supported(self) -> bool:
        """A score counts only if it exists and cites evidence (otherwise the scorer abstains)."""
        return self.score is not None and len(self.evidence_ids) > 0


class Profile(BaseModel):
    goal: Goal
    hours_per_week: float = Field(gt=0)
    weeks_available: float = Field(gt=0)

    @property
    def available_hours(self) -> float:
        return self.hours_per_week * self.weeks_available


class AcceptedObjection(BaseModel):
    """An objection the Critic (M12) accepted as evidence-backed. Unsupported ones are discarded."""

    dimension: Dimension
    claim: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class EvaluationRequest(BaseModel):
    idea_id: str = ""
    version: int = Field(default=1, ge=1)
    run_id: str = ""
    profile: Profile
    scores: list[DimensionScore]
    n_sources: int = Field(ge=0)
    n_platforms: int = Field(ge=0)
    estimated_effort_hours: float = Field(ge=0)
    risk_blockers: list[str] = Field(default_factory=list)
    duplicate_products: list[str] = Field(default_factory=list)
    accepted_objections: list[AcceptedObjection] = Field(default_factory=list)
    versions: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _one_score_per_dimension(self) -> EvaluationRequest:
        dims = [s.dimension for s in self.scores]
        if len(dims) != len(set(dims)):
            raise ValueError("duplicate dimension in scores")
        missing = [d.value for d in Dimension if d not in dims]
        if missing:
            raise ValueError(f"missing dimension scores: {missing}")
        return self


class GateResult(BaseModel):
    status: Literal["pass", "fail"]
    detail: str = ""


class Gates(BaseModel):
    evidence: GateResult
    feasibility: GateResult
    risk: GateResult
    duplicate: GateResult


class SensitivityRun(BaseModel):
    description: str
    score: float
    verdict: Verdict
    flipped: bool


class Sensitivity(BaseModel):
    runs: int
    flipped: int
    flips: list[SensitivityRun] = Field(default_factory=list)


class WhatIfOverrides(BaseModel):
    """Concrete edits that /whatif can apply to produce the next version."""

    score_overrides: dict[Dimension, float] = Field(default_factory=dict)
    estimated_effort_hours: float | None = None


class WhatIfOption(BaseModel):
    change: str
    dimension: Dimension | None = None
    delta: float
    new_score: float | None
    new_verdict: Verdict
    new_stability: Stability
    overrides: WhatIfOverrides


class VerdictResult(BaseModel):
    idea_id: str
    version: int
    run_id: str
    verdict: Verdict
    stability: Stability
    score: float | None
    confidence: float | None
    gates: Gates
    weights: dict[Dimension, float]
    thresholds: dict[str, float]
    scores: list[DimensionScore]
    weakest_dimension: Dimension | None
    reasons: list[str]
    what_would_make_go: list[WhatIfOption] = Field(default_factory=list)
    sensitivity: Sensitivity | None
    versions: dict[str, str]
