---
$schema: wanda-ide/spec/1
id: '0039'
title: 'Raise fmql-semantic''s lowest fmql version to the one its tests run on'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, semantic, packaging]
ac:
  - id: ac-1
    text: 'fmql-semantic requires fmql 0.3.0 or later.'
    state: done
  - id: ac-2
    text: 'The plugin''s CHANGELOG says so.'
    state: done
runs:
  - 20261218T004005Z-0039-raise-fmql-semantics-lowest-fmql-version-to-the-one-its-tests-run-on
---

# Raise fmql-semantic's lowest fmql version to the one its tests run on

## Goal

fmql-semantic says it works with fmql 0.2 and later, but its tests only ever run against fmql 0.3.0. Make the declaration true.

## Decisions

- [x] The lowest version is raised to what the tests run on, rather than tested in a CI job that installs fmql 0.2.

## Report

- ac-1: `packages/fmql-semantic/pyproject.toml` now declares `fmql>=0.3.0` (the only place the package declares it), and `docs/fmql-semantic.md`, which lists the declaration, matches. `uv build --no-sources` of fmql-semantic into a temporary folder outside the repository gives `Requires-Dist: fmql>=0.3.0` in the wheel's METADATA. `uv lock --check` passes: uv.lock records no specifier for the workspace copy of fmql, so it needed no change. Nothing else in the package changes behaviour, so there is no test that fails before the change and passes after it. Decision recorded in `docs/decisions/0029-fmql-semantic-declares-the-fmql-version-its-tests-run-on.md`.
- ac-2: `packages/fmql-semantic/CHANGELOG.md` has a new `## [Unreleased]` section with a `### Changed` entry: "Requires `fmql` 0.3.0 or later (was 0.2 or later)". The version and date are left for the release, which renames the heading to `## [<version>] - <date>` as `make release-check` requires (ADR 0029).
