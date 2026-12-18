---
id: 0029
title: fmql-semantic declares the fmql version its tests run on
status: accepted
date: 2026-12-18
context_task: 0039
---

## Context

`fmql-semantic` declared `fmql>=0.2`, but its tests run only against the workspace copy of fmql, which is 0.3.0 plus commits made since the `core-v0.3.0` tag. Nothing checked that it works with 0.2, so the declaration promised a version that was never tried.

Two ways to make the declaration true:

- Test against fmql 0.2 in a CI job that installs it.
- Raise the lowest declared version to the one the tests run on.

## Decision

- The lowest version is raised to `fmql>=0.3.0` in `packages/fmql-semantic/pyproject.toml`, the file that declares the requirement, and in `docs/fmql-semantic.md`, which lists it.
- The plugin must work on the released 0.3.0, not only on the workspace copy. Two things it used came after the tag, and are removed: `ConfigError` is now defined in `fmql_semantic.errors` (a subclass of `FmqlError`) instead of imported from `fmql.errors`, and `test_search_to_update_pipe_runs` is skipped when `fmql update --help` shows no stdin form, because `fmql update ... -` is not in 0.3.0.
- No CI job installs fmql 0.2. A declared floor that the tests cover is cheaper to keep true than a second test run for a version nobody needs to use.
- The change is recorded under `## [Unreleased]` in the plugin's CHANGELOG, not as a version. Choosing the version number and date is part of a release: when the release is cut, that heading is renamed to `## [<version>] - <date>`, which `make release-check` requires.

## Consequences

- Someone on fmql 0.2 who installs or upgrades `fmql-semantic` gets fmql upgraded with it. The plugin no longer runs on 0.2.
- fmql 0.3.0 is already on PyPI (tag `core-v0.3.0`), and the plugin imports and runs on it. The check was to put the `core-v0.3.0` source of fmql on `PYTHONPATH` and run the affected tests; the old code failed there with `ImportError: cannot import name 'ConfigError'`.
- Against 0.3.0 the pipe test is skipped, so the `search | update -` command in the skill reference is tested only against a newer fmql. A later change that makes the plugin need something fmql added after 0.3.0 declares the first released version that has it.
- `make release-check` installs this clone's fmql wheel (ADR 0028), so it does not test the floor against the PyPI release. That was true before this decision and is unchanged by it.
- A later change that makes the plugin need a newer fmql raises this floor in the same change, once that fmql is released.
