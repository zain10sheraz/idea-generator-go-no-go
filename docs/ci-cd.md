# CI/CD

## GitHub Actions (`.github/workflows/pr-checks.yml`), runs on every pull request into `main`

| Job | What it checks | State today |
|---|---|---|
| `lint-and-types` | `ruff check .`, `mypy scripts` | Active |
| `tests` | `pytest -q` | Active (tests for `scripts/`) |
| `docs-links` | Relative links in all Markdown files resolve | Active |
| `docker-build-and-scan` | Builds every `services/*/Dockerfile`, Trivy scan fails on CRITICAL | Passes with "nothing to build" until Phase 4 adds Dockerfiles |
| `manifest-validation` | `kubeconform -strict` on `k8s/` | Passes with "nothing to validate" until Phase 4 adds manifests |

Still to add in later phases: the verdict-engine tests (Phase 2, picked up automatically via `testpaths`), UI component tests (Phase 9), and the retrieval quality gate (Phase 6).

## Jenkins (`Jenkinsfile`)

Today: checkout, install, lint/types, tests, docs links, polling the repo every 2 minutes. Build/push/deploy/smoke/nightly-evaluation stages come in Phases 4 and 11. Jenkins has not been run yet, so no Jenkins screenshot exists.

## Proposed protection for `main` (NOT applied; needs the owner's approval)

- Require a pull request before merging.
- Required status checks: `lint-and-types`, `tests`, `docs-links`, `docker-build-and-scan`, `manifest-validation`.
- Required approving reviews: 0 (solo project; GitHub does not allow self-approval, see ADR 0001).
- Block force pushes and deletion of `main`.

## Running the same checks locally

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt   # Windows; use .venv/bin/python on Linux/macOS
.venv/Scripts/python -m ruff check .
.venv/Scripts/python -m mypy scripts
.venv/Scripts/python -m pytest -q
.venv/Scripts/python scripts/check_docs_links.py
```
