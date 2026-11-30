# Development Roadmap

Each phase uses its own feature branch and its own pull request into `main`. Nothing is merged without the owner's explicit approval, and the next phase does not start until the current one is approved.

| Phase | Branch | Objective | Main requirements |
|---|---|---|---|
| 0 | `feature/project-foundation` | Requirements mapping, architecture, repo skeleton, templates, docs | R-01..R-06, S-01, S-04, S-05 |
| 1 | `feature/testing-ci-cd` | Lint/type/test tooling, GitHub Actions PR checks, Jenkinsfile skeleton, protected `main` (needs your OK to change settings) | P-01..P-03 |
| 2 | `feature/verdict-engine` | M11: gates, weights, confidence, thresholds, challenge, sensitivity, what-if; full unit tests incl. DESC 5.4 example | V-01..V-16, U6, U7, U10 |
| 3 | `feature/backend-api` | M1 API gateway, M2 Postgres/Redis, migrations, auth, schemas, layered backend, compose for dev | U1, U9, P-11 |
| 4 | `feature/docker-kubernetes` | Dockerfiles, manifests, probes, HPA, NetworkPolicy, rollout/rollback; thin end-to-end skeleton on Kubernetes | P-04..P-10, R-08 |
| 5 | `feature/data-ingestion` | M5 tool layer, M4 scouts (3 sources), M6i ingestion toward 1,500+ real cards | D-01..D-03, D-07 |
| 6 | `feature/rag-pipeline` | M6 hybrid search, rerank, filters, citations, freshness/coverage, 20-query evaluation + CI gate | D-04..D-06 |
| 7 | `feature/niche-analyst` | M7 niches, trends, gaps | M7 |
| 8 | `feature/multi-agent-system` | M3 state machines, M8 debate, M9 scorers + rubrics, M12 guardrails, budgets, approval flow | U2..U5, U8, A-02, A-07 |
| 9 | `feature/frontend-dashboard` | React UI for every user capability | U1..U10 |
| 10 | `feature/fine-tuning` | M10t pipeline, M10 serving with fallback, comparison (only as far as hardware allows, honestly reported) | F-01..F-08 |
| 11 | `feature/agenticops` | M13 traces, replay, registry, eval harness, drift, dashboard | A-01..A-07 |
| 12 | `feature/verdict-tuning` | Labelled set, confusion matrices before/after, threshold tuning, end-to-end checks, resource measurements | V-17, P-07 |
| 13 | `feature/submission-docs` | Report, screenshots, decision records, AI log, contribution table, submission checklist | S-02..S-05, R-07 |

Large phases (4, 5, 8, 9) may be split into several PRs. Phase order may change when dependencies require it; changes are recorded here in a PR.

## Per-phase PR contents

Objective, requirements covered, files changed, architecture decisions, tests run with real output, remaining issues.

## Risks and resource limits (measured on the development machine on 2026-11-30)

| Risk | Fact | Mitigation |
|---|---|---|
| RAM | About 7.8 GB total. 12+ services plus Postgres, Redis, a vector store, Jenkins and a local cluster will not all fit comfortably | Prefer pgvector (no extra service); small per-service limits; start only what a test needs; measure with `kubectl top` |
| No GPU | No NVIDIA GPU detected | Train on free Colab/Kaggle GPU (needs your Google/Kaggle account); local CPU only for serving a quantised model |
| Docker | `docker` CLI present, but the daemon was **not running** | Start Docker Desktop before Phase 1/4 |
| Cluster NetworkPolicy | Default kind CNI does not enforce policy | Use minikube with Calico (`--cni=calico`) or kind + Calico; test the policy explicitly |
| Jenkins reachability | GitHub webhooks cannot reach a laptop | SCM polling (no tunnel needed) |
| Hosted LLM access | Needed for label drafting, fallback and comparison; needs an API key and budget | You provide the key; kept in a Kubernetes Secret / local `.env`, never committed. If unavailable, the report will say so |
| Data sources | Reddit and Product Hunt need API keys | Start with Hacker News, GitHub and one more keyless/low-friction source; real data only |
| Public repo | The repo is public | No secrets, no private data, no large weights in Git |
| Solo scope | 14 modules + pipeline + report is large for one person | Thin vertical slice first (Phase 4); depth added per phase; every limit documented honestly |
| Branch protection | Requires a GitHub settings change | Will be proposed in Phase 1 and applied only with your approval |
