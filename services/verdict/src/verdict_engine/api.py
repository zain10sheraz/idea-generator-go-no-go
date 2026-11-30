"""HTTP interface of M11: POST /verdict, POST /whatif, GET /health, GET /ready."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException

from verdict_engine.config import EngineConfig, load_config
from verdict_engine.core import apply_overrides
from verdict_engine.engine import evaluate
from verdict_engine.models import EvaluationRequest, VerdictResult, WhatIfOverrides


class WhatIfRequest(EvaluationRequest):
    """An evaluation request plus the edits to apply before re-evaluating."""

    overrides: WhatIfOverrides


def create_app(config: EngineConfig | None = None) -> FastAPI:
    app = FastAPI(title="M11 Verdict Engine", version="1")
    state: dict[str, EngineConfig | None] = {"cfg": config}

    def current() -> EngineConfig:
        cfg = state["cfg"]
        if cfg is None:
            try:
                cfg = load_config()
            except (OSError, ValueError) as exc:
                raise HTTPException(status_code=503, detail=f"rules not loadable: {exc}") from exc
            state["cfg"] = cfg
        return cfg

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    def ready() -> dict[str, str]:
        cfg = current()
        return {"status": "ready", "engine": cfg.engine_version}

    @app.post("/verdict", response_model=VerdictResult)
    def verdict(req: EvaluationRequest) -> VerdictResult:
        return evaluate(req, current())

    @app.post("/whatif", response_model=VerdictResult)
    def whatif(req: WhatIfRequest) -> VerdictResult:
        base = EvaluationRequest.model_validate(req.model_dump(exclude={"overrides"}))
        return evaluate(apply_overrides(base, req.overrides), current())

    return app


app = create_app()
