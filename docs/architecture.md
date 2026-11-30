# Architecture

Derived from `Project.pdf` Figure 1 and `Project_Guide.pdf` sections 2, 3 and 9. This is the **planned** design. Nothing described here is implemented yet.

## Principles

- One container per module, all on Kubernetes (namespace `idea-validator`). Docker Compose is for local development only.
- Everything exchanges JSON. Each schema is defined once (Pydantic), validated on input and output, and kept in the repo.
- Models give evidence-backed scores. **Only M11 (plain code) decides the verdict.**
- Fetched web text is data, never instructions.
- Only M5 can reach the internet (enforced by NetworkPolicy).

## Module map and communication

```
Browser
  |
  v
M1 Web UI + API Gateway  (only public entrance; SSE live stream)
  |
  v
M3 Orchestrator (state machines: Discover, Validate) <---> M2 Profile/Session/Cache (Postgres + Redis)
  |        |            |                         <---> M12 Critic + Guardrails
  |        |            +--> M9 Validation agents --> M10 Scoring model (/score) --> M11 Verdict Engine (/verdict, /whatif)
  |        +--> M8 Idea Generator agents (Ideator, Gap Analyst, Skeptic)
  +--> M7 Niche + Trend Analyst
           \        |         /
            v       v        v
          M6 Knowledge Base (RAG)  (/search; the source of all evidence)
                    ^
                    | M6i Ingestion jobs (dedupe, chunk, embed, index)
                    | M4 Scout agents (CronJob + on demand)
                    v
          M5 Tool Layer  (/fetch) ---> internet (allow-listed domains only)

M13 AgenticOps  <--- traces from every module (POST /trace)
M10t Fine-tuning pipeline (offline) ---> model artifact used by M10
M14 Platform: GitHub, GitHub Actions, Jenkins, registry, Kubernetes
```

| Module | Public/internal | Key endpoints (GUIDE 3) | Stores |
|---|---|---|---|
| M1 | Public | `/auth/*`, `/profile`, `/discover`, `/validate`, `/runs/{id}[/events\|/answer\|/approve]`, `/ideas*`, `/compare`, `/metrics` | none |
| M2 | Internal | repository layer used by M1/M3 | Postgres, Redis |
| M3 | Internal | run control | run state in Postgres |
| M4 | Job/internal | calls M5 only | none |
| M5 | Internal | `POST /fetch` | fetch cache |
| M6 | Internal | `POST /search` | Postgres (cards) + vector store |
| M6i | Job | n/a | writes to M6 stores |
| M7 | Internal | niche queries | `niches`, `niche_stats` |
| M8, M9 | Internal | agent calls | none |
| M10 | Internal | `POST /score`, `/health`, `/ready` | model weights (volume or registry) |
| M11 | Internal | `POST /verdict`, `/whatif` | rules from ConfigMap |
| M12 | Internal | `POST /check` | none |
| M13 | Internal | `POST /trace`, `GET /runs/{id}/trace`, `/metrics` | `traces/*.jsonl`, `eval/results/*.json` |

Every service also exposes `/health` and `/ready`.

## Workflows

**Validate** (DESC 3.2): intake and clarify, retrieve evidence (M6, scout on demand via M4/M5), four scorers in parallel (M9 + M10), computed features (M6/M7), verdict (M11), challenge (M8 Skeptic + M12 Critic), stability and what-if (M11), verdict card with trace and cost (M1/M13).

**Discover** (DESC 3.1): request with profile, pick niches (M7 + M6), Ideator, Gap Analyst, Skeptic, Critic (loop up to 3 rounds), survivors go through Validate, ranked results.

## Data model (GUIDE Figure 1)

- **Postgres, application (M2):** `users`, `profiles`, `ideas`, `idea_versions`, `verdicts`, `dimension_scores`, `approvals`, `traces_index`, `conversations`.
- **Postgres, knowledge base (M6/M7):** `cards`, `card_sources`, `niches`, `niche_stats`, `ingestion_runs`.
- **Vector store:** `chunk_id`, `card_id`, `embedding`, `date`.
- **Redis:** cache entries only (verdict and retrieval) with TTL; keys include profile and rubric version.
- **Files on volumes:** `traces/*.jsonl`, versioned `prompts/` and `rubrics/` (in git), `eval/results/*.json`.

## Planned repository layout

```
README.md
docs/                 requirements, architecture, roadmap, decisions/, AI log, contributions
services/             one folder per deployable module (own Dockerfile each)
jobs/                 ingestion, finetune, evaluation
rubrics/              one versioned file per dimension
config/               weights, thresholds, floors, budgets (become ConfigMaps)
eval/                 labelled sets, retrieval queries, results
k8s/                  manifests
.github/workflows/    pull request checks
Jenkinsfile           delivery pipeline (Phase 1/4)
docker-compose.yml    local development (Phase 3/4)
```

Service folders are created when each module is implemented, not before.

## Open technology decisions (to be recorded as ADRs when made)

| Decision | Leading option | Reason | Decided |
|---|---|---|---|
| Vector store | pgvector inside the existing Postgres | One fewer service on an ~8 GB machine; GUIDE only requires "vector store (PVC)" | No |
| Keyword half of hybrid search | Postgres full-text search or BM25 library | Avoids another service | No |
| Embedding model | small open sentence-transformer, CPU | No GPU available locally | No |
| Hosted LLM (labelling, fallback, comparison) | to be chosen by the user; needs an API key | Cost and key ownership are the user's call | No |
| Scoring base model | 1B-3B open model | Per spec; training on free Colab/Kaggle GPU | No |
| Manifests | plain YAML + Kustomize overlays | Less tooling than Helm | No |
| UI | React + Vite + Tailwind | Per master prompt | Yes (master prompt) |
| Backend | Python 3.12 + FastAPI | Per master prompt | Yes (master prompt) |
