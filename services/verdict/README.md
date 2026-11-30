# M11 Verdict Engine

Plain Python, no LLM, no network. Same input gives the same output. Rules come from `config/verdict.yaml`
(override with `VERDICT_CONFIG_PATH`; in Kubernetes this is a ConfigMap, Phase 4).

- `models.py` request/response schemas (Guide 2.2, 2.3)
- `rules.py` weighted score, confidence, floor, classification, challenge, hard gates
- `sensitivity.py` 14-run sensitivity check
- `core.py` decision flow (Project.pdf Figure 4)
- `whatif.py` "what would make this GO"
- `api.py` `POST /verdict`, `POST /whatif`, `GET /health`, `GET /ready`

Run the tests from the repository root:

    python -m pytest -q --cov=verdict_engine

Design decisions and boundary readings: `docs/decisions/0002-verdict-engine-rules-and-readings.md`.
