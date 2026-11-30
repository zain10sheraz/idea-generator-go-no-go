# Idea Generator with Go / No-Go

**CS4032 – Software Construction and Development**

An AI-powered multi-agent platform for discovering, analyzing and validating software project and startup ideas.

## Project Overview

The platform helps students discover new ideas or validate existing ideas using AI agents, evidence-based research, RAG, scoring models and a deterministic verdict engine.

Two workflows:

- **Discover:** the student gives a profile (skills, hours, team size, compute, goal). The system proposes and ranks fitting ideas.
- **Validate:** the student submits an idea. The system returns GO, PIVOT, NO-GO or INSUFFICIENT EVIDENCE with the evidence behind it, what would change it, and how stable it is.

The language model never decides the verdict. Models produce evidence-backed scores; a deterministic, unit-tested engine (M11) turns them into the verdict.

## Development Status

**Phase 0 (project foundation) in review.** No application code exists yet. Nothing in this repo is runnable until later phases land. See the [roadmap](docs/roadmap.md).

## Documentation

| Document | Purpose |
|---|---|
| [docs/requirements-checklist.md](docs/requirements-checklist.md) | Every requirement from the official PDFs, mapped to modules and phases, with status |
| [docs/architecture.md](docs/architecture.md) | Planned modules, communication, data model |
| [docs/roadmap.md](docs/roadmap.md) | Phases, branches, risks and resource limits |
| [docs/decisions/](docs/decisions/) | Design decision records |
| [docs/ai-usage-log.md](docs/ai-usage-log.md) | Truthful log of AI-assisted work |
| [docs/contributions.md](docs/contributions.md) | Contribution table (individual project) |

Setup, run, test and deployment instructions will be added as each phase is implemented.

## Development workflow

`main` is stable and is never pushed to directly. Every change is developed on a feature branch (for example `feature/verdict-engine`), opened as a pull request, reviewed, and merged only after the owner's explicit approval. Commits follow Conventional Commits (`feat(verdict): add duplicate gate`).

## Developer

Zain Sheraz

GitHub: [zain10sheraz](https://github.com/zain10sheraz)

This is an individual project. AI assistance (Claude Code) is recorded in the [AI-usage log](docs/ai-usage-log.md).
