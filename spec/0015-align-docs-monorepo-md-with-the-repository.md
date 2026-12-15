---
id: '0015'
title: Align docs/monorepo.md with the repository
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The layout (line 11) and "READMEs" (line 59) describe the root `README.md` as the root-README decision below settles it.'
    state: open
  - id: ac-2
    text: 'The layout (line 18) says that `fmql-semantic` has been released, not that it "lands in a later release", and "Migration" (lines 66–76) is marked as done.'
    state: open
  - id: ac-3
    text: 'Only `docs/monorepo.md` changes.'
    state: open
---

# Align docs/monorepo.md with the repository

## Goal

Make `docs/monorepo.md`, the description of how the repository holds its packages, match the repository as it is, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`docs/monorepo.md`"; `stack.md`, "What could not be determined", noted the README point first).

- **Root README (ac-1).** `README.md` at the root is a symlink to `packages/fmql/README.md` (`ls -l README.md`), so GitHub's home page shows the core package's README, not "a monorepo overview" that "lists packages with one-line descriptions, links to each package's PyPI page and subdirectory". The core README does carry a "Plugins" table with `fmql-semantic`, which covers part of what the overview was meant to do. Which of the two is wanted is a choice for a person: see the decision.
- **Release state (ac-2).** Tags `semantic-v0.1.0`, `semantic-v0.1.1` and `semantic-v0.1.2` exist; `packages/fmql-semantic/pyproject.toml` says `0.1.3`. The move into `packages/` was commit `b270ea5` ("Convert to uv-workspace monorepo"), and the `core-v*` / `semantic-v*` workflows exist (`.github/workflows/publish-core.yml`, `publish-semantic.yml`). Step 5's repository settings (branch protection, tag rulesets) live on GitHub and cannot be checked from here (`infrastructure.md`).
- The rest holds: per-package `pyproject.toml`, version, `CHANGELOG.md` and README; the uv workspace (`[tool.uv.workspace] members = ["packages/*"]`); tag-driven publishing per package; CI running every package on every pull request (`.github/workflows/ci.yml`, matrix with `fail-fast: false`).

## Decisions

- [ ] Root `README.md`: is `docs/monorepo.md` right that it should be a short monorepo overview (then a separate spec replaces the symlink with one, and this spec keeps that wording), or is the symlink to the core README what is wanted (then this spec describes the symlink)?
