# Requirements Checklist

Source of truth: `Project.pdf` (the description, "DESC") and `Project_Guide.pdf` ("GUIDE").
Status values: `Not started` / `In progress` / `Done (tested)`. Nothing is marked Done until it has been run and tested.
"Phase" refers to [roadmap.md](roadmap.md).

## 1. Project-level rules (DESC 1.3, GUIDE 4.2, 5)

| ID | Requirement | Phase | Status |
|---|---|---|---|
| R-01 | Group of 2. **Conflict:** this project is solo, see [decisions/0001](decisions/0001-solo-project-and-pr-workflow.md) | 0, 13 | Documented |
| R-02 | Keep an AI-usage log (what AI wrote, what changed, why) | all | In progress |
| R-03 | Collect data only via official APIs / allowed pages; respect robots.txt and rate limits; no private data | 5 | Not started |
| R-04 | Never commit keys or passwords (`.env.example` only) | 0 | In progress |
| R-05 | GitHub repo created day 1; `main` protected; PRs only; required status checks | 0, 1 | In progress (PR workflow in use; branch protection proposed in docs/ci-cd.md, not yet applied) |
| R-06 | One issue per task, linked to its PR; small branches; conventional commits | all | In progress |
| R-07 | Create one merge conflict on purpose, resolve it in a PR, keep the screenshot | 13 | Not started |
| R-08 | Thin end-to-end version on Kubernetes early (GUIDE 12) | 4 | Not started |

## 2. User capabilities (DESC section 2)

| ID | User can | Modules | Phase | Status |
|---|---|---|---|---|
| U1 | Sign up, log in, save and edit a profile; profile changes later recommendations | M1, M2 | 3, 9 | Not started |
| U2 | Discover: ranked ideas, each with a verdict and short reason | M3, M7, M8, M9, M11 | 8 | Not started |
| U3 | Watch agents live: running agent, tool calls, spend | M1, M13 | 8, 9 | Not started |
| U4 | Approve or decline an expensive deep search; cost stated; system waits | M3, M12, M1 | 8 | Not started |
| U5 | Submit an idea, answer only result-changing clarifying questions, see a verdict card | M1, M3 | 8, 9 | Not started |
| U6 | Verdict card: verdict, gates, six scores with evidence links, weights, confidence, stability | M1, M11 | 2, 9 | Not started |
| U7 | "What would make this GO?" gives concrete changes; applying one gives version 2 from the engine | M11, M3, M2 | 2, 8 | Not started |
| U8 | "Challenge" a claim; critic defends or removes it | M8, M12 | 8 | Not started |
| U9 | Compare ideas on all six dimensions; see history and versions | M1, M2 | 3, 9 | Not started |
| U10 | INSUFFICIENT EVIDENCE card says what was missing and does not guess | M11, M1 | 2, 9 | Not started |
| U-x | Same idea gives different verdicts for different profiles (200 h vs 20 h) | M9, M11 | 2, 12 | Not started |

## 3. Modules (DESC section 4)

| Module | Must have | Phase | Status |
|---|---|---|---|
| M1 Web UI + API Gateway | Only entrance; chat, live progress, verdict card, approval prompt, history; API address set at runtime; login; rate limits; input validation; component tests | 3, 9 | Not started |
| M2 Profile, Session, Cache | Postgres (users, profiles, ideas, versions, runs); Redis (cached verdicts and retrieval); migrations; cache keys include profile + rubric versions; visible cache hits; layered backend (routes/services/repositories) | 3 | Not started |
| M3 Orchestrator | Discover + Validate as testable state machines; parallel agents; retries and timeouts; stop at budget and ask the user; re-run only what changed; every decision traced | 8 | Not started |
| M4 Scout agents | At least 3 sources; CronJob + on demand; per-source rate limits and failure handling; internet only through M5 | 5 | Not started |
| M5 Tool Layer | Only exit to the internet; connectors; domain allow-list; rate limits; robots.txt; cache; sanitiser that strips instructions aimed at models; NetworkPolicy | 5, 4 | Not started |
| M6 Knowledge Base (RAG) | Hybrid search + reranking; filters by date/source/niche; card ids for citations; freshness and coverage tracking; retrieval quality measured on at least 20 hand-written queries | 6 | Not started |
| M6i Ingestion jobs | Cards from fetched pages: dedupe, chunk, embed, index; repeatable without duplicates; at least 1,500 cards from at least 3 sources | 5 | Not started |
| M7 Niche + Trend Analyst | Cluster cards into named niches; rising/flat/saturated; monthly time series; gap list feeding M8 and M9 | 7 | Not started |
| M8 Idea Generator agents | Ideator, Gap Analyst, Skeptic; limited debate rounds (max 3); every idea cites gap evidence; ideas defeated with evidence dropped | 8 | Not started |
| M9 Validation agents | Four scorers in parallel (Demand+Pain, Competition+Differentiation, Feasibility, Risk); own rubric, tools, output schema each; computed features + model judgment; every score cites evidence ids or the scorer abstains | 8 | Not started |
| M10 Scoring Model | Fine-tuned 1B-3B model (LoRA/QLoRA) in its own container; at least 300 training examples, at least 60 hand-checked; fallback to hosted model; base vs fine-tuned vs hosted comparison | 10 | Not started |
| M10t Fine-tuning pipeline | Offline data, training, eval; data, scripts and documented commands in the repo | 10 | Not started |
| M11 Verdict Engine | Plain code, no LLM; deterministic; rules in a ConfigMap; unit tests for every gate, threshold edge, sensitivity check and what-if | 2 | Done as library + HTTP API (tested). Rules live in `config/verdict.yaml`; the ConfigMap itself and the container arrive in Phase 4 |
| M12 Critic + Guardrails | Claim check against evidence; injection defence (fetched text is data); input rail; approval above budget | 8 | Not started |
| M13 AgenticOps | Per-run tracing; budgets; prompt + rubric registry; evaluation harness; drift reports; dashboard | 11 | Not started |
| M14 Platform | Protected main + PRs; GitHub Actions on every PR; Jenkins for delivery; one Docker image per module; full Kubernetes deployment with rollout and rollback | 1, 4 | Not started |

## 4. Verdict rules (DESC section 5, GUIDE 10)

Weights were checked against DESC 5.3 and match the table in the master prompt.

| ID | Rule | Reading adopted (ambiguities flagged) | Status |
|---|---|---|---|
| V-01 | Six dimensions scored 0-5 with confidence 0-1 and evidence ids | - | Done (tested, Phase 2) |
| V-02 | Gate order: Evidence, Feasibility, Risk, Duplicate. A failed gate decides the verdict | - | Done (tested, Phase 2) |
| V-03 | Evidence gate: at least 3 independent sources on at least 2 platforms, else INSUFFICIENT EVIDENCE | - | Done (tested, Phase 2) |
| V-04 | Feasibility gate: build effort fits available hours, else NO-GO with hours gap | - | Done (tested, Phase 2) |
| V-05 | Risk gate: no legal/safety blocker, else NO-GO with blocker named | - | Done (tested, Phase 2) |
| V-06 | Duplicate gate: no same-user clone unless Differentiation >= 3, else NO-GO with product named | "3 or more" read as >= 3 | Done (tested, Phase 2) |
| V-07 | Weighted score = sum(weight x score) / 5, giving 0-100; weights sum to 100; presets per goal | Presets may be changed only with justification | Done (tested, Phase 2) |
| V-08 | Confidence = 0.7 x mean dimension confidence + 0.3 x min(1, sources/5); below 0.5 is INSUFFICIENT EVIDENCE | "Below 0.5" read as < 0.5 | Done (tested, Phase 2) |
| V-09 | GO: score >= T_go (70) and no score below floor (1.5) on the first five dimensions | "At least" read as >= 70; floor breach read as < 1.5; Learning excluded from floor | Done (tested, Phase 2) |
| V-10 | PIVOT: T_no <= score < T_go, or floor breach; names the weakest dimension | T_no = 50 read as inclusive for PIVOT ("Below T_no is NO-GO") | Done (tested, Phase 2) |
| V-11 | NO-GO: score < T_no (50) | - | Done (tested, Phase 2) |
| V-12 | Challenge: each accepted objection lowers the matching score by 0.5 (max 1.0 total) and confidence by 0.1; unsupported ones discarded | Confidence floor at 0 assumed | Done (tested, Phase 2) |
| V-13 | Sensitivity: each weight +/-20% (difference shared proportionally among others) and least-confident score +/-1; any verdict flip gives BORDERLINE and shows what flips it | Scores clamped to 0-5 assumed | Done (tested, Phase 2) |
| V-14 | What-would-make-GO: smallest change that changes the verdict; applying it re-runs scorers + engine and creates a new version | "Smallest" metric to be defined and documented in Phase 2 | Done for single-change suggestions (tested, Phase 2); see ADR 0002 |
| V-15 | Same input gives same output; rules loaded from a ConfigMap; versions recorded in every verdict | - | Done (tested, Phase 2) |
| V-16 | Worked example (DESC 5.4) used as a unit test: 70.5 GO; Feasibility weight 25 to 20 gives about 69.9 so GO/BORDERLINE; Competition 2 to 3 gives 73.5 and about 73.1 | Arithmetic re-derived by hand in Phase 0: 69.87 | Done (tested, Phase 2) |
| V-17 | Tuning: own labelled set (never used for model training); before/after confusion matrices; false-GO reported separately; final values in the ConfigMap | - | Not started |

## 5. Data and RAG (DESC 4, GUIDE 5, 2.1)

| ID | Requirement | Phase | Status |
|---|---|---|---|
| D-01 | At least 3 sources (e.g. Hacker News, GitHub, YC; Product Hunt/Reddit optional) | 5 | Not started |
| D-02 | At least 1,500 idea cards; every card keeps source + URL; snapshot of card data kept | 5 | Not started |
| D-03 | Ingestion repeatable without duplicates; dedupe, chunk (keeping card id), embed, index | 5 | Not started |
| D-04 | Hybrid search + rerank; filters by date, source, niche; evidence ids like `card_8f21#c2` | 6 | Not started |
| D-05 | Freshness and coverage tracking | 6 | Not started |
| D-06 | At least 20 hand-written retrieval queries with measured quality; retrieval quality gate in CI | 6, 1 | Not started |
| D-07 | Fetched text is data, never instructions (sanitiser in M5, defence in M12) | 5, 8 | Not started |

## 6. Fine-tuning (DESC M10/M10t, GUIDE 6)

| ID | Requirement | Phase | Status |
|---|---|---|---|
| F-01 | At least 300 (idea, evidence, dimension) examples covering all six dimensions and score levels | 10 | Not started |
| F-02 | Labels drafted by a hosted model; at least 60 checked by hand and marked | 10 | Not started |
| F-03 | Split by idea (not by row), e.g. 80/20; labelled set from V-17 never used for training | 10 | Not started |
| F-04 | LoRA/QLoRA on a 1B-3B open model; settings (rank, lr, epochs, batch size) recorded | 10 | Not started |
| F-05 | Served in its own container with `POST /score`, `/health`, `/ready`; weights not in Git | 10 | Not started |
| F-06 | Schema-validate output; retry once; fall back to hosted model and log it | 10 | Not started |
| F-07 | Comparison table of base, fine-tuned, hosted: MAE, share within 1 point, valid-JSON rate, real-evidence-id rate, latency, cost | 10 | Not started |
| F-08 | One example where fine-tuning did not help, with explanation | 10 | Not started |

## 7. AgenticOps (GUIDE 7)

| ID | Requirement | Phase | Status |
|---|---|---|---|
| A-01 | Trace record for every step, tool call and model call under one run id; replay command | 8, 11 | Not started |
| A-02 | Budgets on tokens, pages, steps, cost; over budget means stop or ask the user | 8, 11 | Not started |
| A-03 | Versioned prompt and rubric registry; each verdict records versions used | 11 | Not started |
| A-04 | Evaluation harness (agreement, confusion matrix, behaviour checks) as a Kubernetes Job and nightly in Jenkins | 11 | Not started |
| A-05 | Drift report after each ingestion: freshness, niche coverage, verdict-distribution shift | 11 | Not started |
| A-06 | Dashboard: cost per verdict, latency per agent, cache hit rate, fallbacks, approvals, blocked injections | 11 | Not started |
| A-07 | Behaviour tests with recorded model responses: invalid scorer JSON, tool timeout, empty source, poisoned page | 8, 11 | Not started |

## 8. Platform (DESC M14, GUIDE 4, 8, 9)

| ID | Requirement | Phase | Status |
|---|---|---|---|
| P-01 | Protected `main`, PRs, required checks | 1 | Not started |
| P-02 | GitHub Actions on every PR: lint + type check, unit tests (verdict engine), UI component tests, retrieval gate, Docker build + image scan, manifest validation | 1 | In progress (workflow written; lint, tests and docs-link checks pass locally; remote run pending; verdict/UI/retrieval gates come with their phases) |
| P-03 | Jenkinsfile: checkout, build/tag by commit SHA, push, deploy to test cluster, smoke test, nightly full eval vs baseline; failure stops the pipeline | 1, 4 | In progress (CI stages written, never run on Jenkins yet; delivery stages in Phase 4) |
| P-04 | One Docker image per module (at least 6 distinct); multi-stage, non-root, pinned versions, `.dockerignore`, tagged by SHA, scanned in CI | 4 | Not started |
| P-05 | Kubernetes namespace `idea-validator`: Deployments, Services, StatefulSets/PVCs, CronJobs, Jobs, ConfigMaps, Secrets, Ingress | 4 | Not started |
| P-06 | `/health` and `/ready` on every service; liveness + readiness probes | 4 | Not started |
| P-07 | Requests and limits from `kubectl top` measurements | 4, 12 | Not started |
| P-08 | HPA on the API gateway | 4 | Not started |
| P-09 | Default-deny NetworkPolicy; only M5 reaches the internet; tested from a non-M5 pod (fails) and from M5 (works); CNI must enforce policy | 4 | Not started |
| P-10 | RollingUpdate with maxUnavailable 0; update, then `kubectl rollout undo` demonstrated | 4 | Not started |
| P-11 | `docker-compose.yml` for local dev only | 3, 4 | Not started |

## 9. Submission deliverables (DESC section 6)

| ID | Deliverable | Phase | Status |
|---|---|---|---|
| S-01 | GitHub repo: code, Dockerfiles, workflows, Jenkinsfile, `k8s/`, fine-tuning data + scripts, rubrics, eval sets, README that starts the system | all | In progress |
| S-02 | Report PDF, max 10 pages excluding screenshots, with the sections listed in DESC 6 item 2 | 13 | Not started |
| S-03 | Screenshots with one-line captions (list in DESC 6 item 3), taken only from the real running system | 13 | Not started |
| S-04 | AI-usage log + at least 3 short decision records in `docs/decisions/` | all | In progress |
| S-05 | Contribution table (one developer) matching git history | 13 | In progress |

## 10. Conflicts, ambiguities and limits found

1. **Group of 2 vs solo.** DESC says groups of 2, with cross-review and a table signed by both members. Handled by [ADR 0001](decisions/0001-solo-project-and-pr-workflow.md). The report will state it. The decision on whether this is acceptable to the course staff is yours.
2. **"One review from the other member" (GUIDE 4.2).** Not possible solo. `main` will require a PR and passing checks but zero approving reviews. GitHub does not let an author approve their own PR.
3. **"Six scores" vs "four scorers".** The Competition + Differentiation scorer must emit two dimension scores. Learning/Portfolio has no scorer of its own in M9; ownership to be decided in Phase 8 (likely computed from profile interests and idea skills, plus model judgment).
4. **Learning dimension has no floor** (floor applies to the "first five"). Implemented as written.
5. **Boundary handling** is not fully specified for exact T_go, T_no, floor and confidence values. The readings in section 4 are the ones I will implement and document. Please confirm or correct them before Phase 2.
6. **Docker mismatch in the guide:** the Dockerfile pattern is Python-only. The React UI will need its own build image, e.g. Node build stage then a static server.
7. **Resource limits**, see [roadmap.md](roadmap.md) "Risks".
