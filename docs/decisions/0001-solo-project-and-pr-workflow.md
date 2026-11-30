Title: Solo development with PR-only workflow
Status: Accepted (by the project owner, 2026-11-30)
Context: The project description requires a group of 2, cross-review of pull requests, and a contribution table signed by both members. This project is done by one student. GitHub does not let an author approve their own pull request.
Options: (1) Invent a second member and reviews; (2) work solo and document the deviation; (3) push directly to `main`.
Decision: Work solo. Every change goes through a feature branch and a pull request into `main`. The owner reviews and merges each PR personally, and nothing is merged without explicit approval. `main` will require a pull request and passing checks, with zero required approving reviews.
Why: Option 1 would be fabrication. Option 3 would drop the traceability the course asks for (protected main, PRs, required checks).
Cost: No independent review. Mitigated by CI checks, the PR template checklist, and the owner's own review of each diff.
AI use: Written by Claude Code from the owner's instructions; the owner decides and approves.
