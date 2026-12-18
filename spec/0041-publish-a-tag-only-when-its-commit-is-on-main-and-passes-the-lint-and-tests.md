---
$schema: wanda-ide/spec/1
id: '0041'
title: 'Publish a tag only when its commit is on main and passes the lint and tests'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, release, ci]
ac:
  - id: ac-1
    text: 'Each publish workflow stops before building when the tagged commit fails the lint or tests that CI runs for its package.'
    state: done
  - id: ac-2
    text: 'Each publish workflow stops before building when the tagged commit is not on `main`.'
    state: done
  - id: ac-3
    text: 'Every doc that describes what the publish workflows check names the lint, the tests and the check for `main`.'
    state: done
runs:
  - 20261218T004005Z-0041-publish-a-tag-only-when-its-commit-is-on-main-and-passes-the-lint-and-tests
---

# Publish a tag only when its commit is on main and passes the lint and tests

## Goal

Today a pushed tag publishes its commit to PyPI with no lint, no tests and no check that the commit is on `main`. Make the publish workflows check the commit before they build it.

## Notes

These checks first run for real at the next tag push, which publishes to PyPI. By default, `actions/checkout` fetches only the tagged commit, which is not enough to tell whether `main` holds it.

## Decisions

- [x] A tag publishes only when its commit is on `main` and passes the lint and tests, because today a tag on any commit publishes untested code.

## Report

- ac-1: Added the composite action `.github/actions/check-package` (lint plus coverage tests, moved out of `ci.yml`, which now uses it) and a `check` job in `publish-core.yml` and `publish-semantic.yml` that runs it for the workflow's own package; `build` now needs `check`. YAML of all workflows and the action parses (`uv run python -c yaml.safe_load`); the checks themselves can only run for real on GitHub (see the task notes).
- ac-2: The `verify` job of both publish workflows checks out with `fetch-depth: 0` and fails with an error unless `git merge-base --is-ancestor HEAD origin/main` succeeds; `check` and `build` need `verify`. The git command was tried locally: it exits 1 for this feature branch's commit, which is not on `main`.
- ac-3: `docs/monorepo.md` (the only doc describing the publish checks; found with grep) now names the check for `main`, the lint and tests, and the version check. ADR 0030 records the design.
