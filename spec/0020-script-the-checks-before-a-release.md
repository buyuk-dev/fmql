---
id: '0020'
title: Script the checks before a release
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, release]
ac:
  - id: ac-1
    text: '`make release-check PKG=fmql` and `make release-check PKG=fmql-semantic` read the version from `packages/<pkg>/pyproject.toml` and fail, naming the problem, when `packages/<pkg>/CHANGELOG.md` has no `## [<version>] - YYYY-MM-DD` entry or when the tag `core-v<version>` (for `fmql`) or `semantic-v<version>` (for `fmql-semantic`) already exists in the clone.'
    state: open
  - id: ac-2
    text: 'The check runs `make lint` and `make test` and stops at the first failure.'
    state: open
  - id: ac-3
    text: 'The check builds the sdist and the wheel of the package into a temporary folder outside the repository (not `dist/`), installs the wheel into a fresh virtual environment (for `fmql-semantic`, together with a wheel built from the workspace `fmql`), and asserts there that `fmql version` prints the version (for `fmql`), and that `fmql list-backends --format json` shows `grep` loaded and, for `fmql-semantic`, `semantic` loaded with the version in its `pyproject.toml`.'
    state: open
  - id: ac-4
    text: 'The check asserts that the wheel holds the import package (`fmql/` or `fmql_semantic/`) and an `entry_points.txt` with the `fmql.search_index` entry it registers (`grep` or `semantic`).'
    state: open
  - id: ac-5
    text: 'On success the check prints the commands a person runs to release (`git tag -a <prefix>-v<version> -m "<pkg> <version>"` and `git push origin <prefix>-v<version>`) and runs neither: it creates no tag, pushes nothing and uploads nothing.'
    state: open
  - id: ac-6
    text: 'As the Decisions settle, both publish workflows (`.github/workflows/publish-core.yml`, `.github/workflows/publish-semantic.yml`) have a job that `build` needs, which runs the same lint and tests as `ci.yml` for that package and fails when the tagged commit is not on `origin/main`.'
    state: open
  - id: ac-7
    text: 'The "Release flow" section of `docs/monorepo.md` lists the release steps: what may be prepared on a branch (version bump, CHANGELOG entry, `make release-check`) and what a person does (merge to `main`, create and push the tag, watch the publish run, check the PyPI page).'
    state: open
  - id: ac-8
    text: '`make help` lists `release-check`; `make lint` and `make test` pass, and `make test` does not run the release check.'
    state: open
---

# Script the checks before a release

## Goal

Turn the part of a PyPI release that is checking into one command an agent can run, so that a person's part shrinks to deciding, tagging and watching.

## Notes

- From `.wanda/architecture/supervision.md`, "Releasing a package to PyPI": a pushed tag `core-v<version>` or `semantic-v<version>` publishes to the real PyPI, which never takes a version twice. The publish workflows check only that the tag's version equals the `pyproject.toml` version; they run no lint and no tests and do not check that the tagged commit is on `main` or that CI passed. "No script, Makefile target or document holds these steps." Release 0.3.0 was a branch with the bump and CHANGELOG entry, merged as PR #16, then `git tag -a core-v0.3.0 -m "fmql 0.3.0"` and `git push origin core-v0.3.0`.
- From `.wanda/architecture/infrastructure.md`, "How it is deployed": the steps, the workflows' three jobs (`verify`, `build`, `publish`), and that CI never builds the distributions before a tag is pushed.
- State in this clone (2026-12-15): `fmql` is at `0.3.0`, the last tag, with unreleased commits and no CHANGELOG entry for them; `fmql-semantic` is bumped to `0.1.3` with a CHANGELOG entry and no `semantic-v0.1.3` tag. So today `make release-check PKG=fmql` should fail on the existing tag and `PKG=fmql-semantic` should pass that step.
- Building: CI builds with `python -m build --outdir ../../dist` in the package folder; the `build` package is not in the `dev` group. uv 0.7.2 here has `uv build --package fmql` and `uv build --package fmql-semantic`, which need no new dependency. Hatchling is the build backend of both packages; their wheels hold only `src/fmql` or `src/fmql_semantic`.
- Installing `fmql-semantic`'s wheel alone would pull `fmql>=0.2` from PyPI; installing it with the workspace `fmql` wheel checks the pair being released. `spec/0006-regression-tests-for-the-semantic-backend.md` asks a person how the `fmql>=0.2` floor is backed.
- A fresh virtual environment installs the dependencies from uv's cache, or from PyPI when the cache lacks one.
- `fmql list-backends --format json` prints a list of `{name, class, loaded, kind, version}` (`architecture.md`, "CLI output").
- The repository root holds old, gitignored build leftovers (`dist/`, `UNKNOWN.egg-info/`); build into a temporary folder so that they are not mixed in.
- `make lint` checks only `packages/*/src` and `packages/*/tests` (`PKG_PATHS` in the `Makefile`); a Python script elsewhere is linted only if `PKG_PATHS` is extended to it.
- The workflow change (ac-6) can only be seen working on GitHub, at the next tag push. The publish job's environment `pypi` and its rules are set on GitHub, not in the repository.
- `docs/monorepo.md` "Release flow" starts at line 39. `spec/0015-align-docs-monorepo-md-with-the-repository.md` edits other lines of the same file (18, 59, 66–76).

## Decisions

- [ ] Whether the publish workflows also run lint and tests and check that the tagged commit is on `origin/main` before building (ac-6). Recommended: yes, since today a tag on any commit publishes untested; it changes what GitHub runs at the next tag push, so a person reviews it. If no, ac-6 is dropped.
- [ ] Where the check lives: (a) a Python script, `scripts/release_check.py`, run with `uv run` from the `Makefile`, with `scripts` added to `PKG_PATHS` so that it is linted (recommended: one language, and it is formatted and linted like the rest); or (b) a shell recipe in the `Makefile`.
