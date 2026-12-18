---
id: 0030
title: The publish workflows check main, the lint and the tests before they build
status: accepted
date: 2026-12-18
context_task: 0041
---

## Context

A pushed `core-v*` or `semantic-v*` tag published its commit to PyPI after one check, that the tag's version matched `pyproject.toml`. A tag on a commit that was not on `main`, or that failed the lint or tests, published all the same, and PyPI never takes a version twice.

Two facts shape the fix:

- `actions/checkout` fetches only the tagged commit by default, which is not enough to tell whether `main` holds it.
- The lint and test commands, and each package's coverage floor, lived in `ci.yml` (and the `fmql` floor again in the `Makefile`); copying them into both publish workflows would give more copies to keep in step.

## Decision

- Each publish workflow's `verify` job checks out with `fetch-depth: 0` and fails unless `git merge-base --is-ancestor HEAD origin/main` succeeds. A tag on an older commit of `main` passes; a tag on a branch not merged into `main` fails.
- A new job `check` (`needs: verify`) runs the lint and tests of the workflow's own package, and `build` needs `check`, so a failure at either stops the run before anything is built. The `check` job runs only after `verify`, so the tests do not run for a commit that is not on `main`.
- The lint, test and coverage steps move into a composite action, `.github/actions/check-package`, which takes only the package folder. `ci.yml` and both publish workflows use it, so the publish checks are the CI checks by construction.
- What coverage measures and its floor live once per package, under `[tool.coverage]` in the package's `pyproject.toml` (`source`, and a new `fail_under`: 84 for `fmql`, 0 for `fmql-semantic`). The action runs `pytest --cov` with no source and no `--cov-fail-under`, so pytest-cov takes both from there, and so does `make cov`. A change to a floor is one edit, and a tag cannot pass a floor CI would fail. Before, the import name and threshold were in the `ci.yml` matrix and `--cov-fail-under=84` in the `Makefile`. The job names in `ci.yml` (`test (fmql)`, `test (fmql-semantic)`) stay the same, so required status checks keep matching. The coverage artifact upload stays in `ci.yml`.
- Only the package being published is checked, as in the CI matrix entry for it, not both packages.

## Consequences

- A release needs the tag pushed after the merge to `main`, which the release steps in `docs/monorepo.md` already order that way.
- The checks run for real at the next tag push; they cannot be run before it, only parsed.
- A publish run adds the CI test job for its package to the time before the build.
