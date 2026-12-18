---
$schema: wanda-ide/spec/2
id: 66
title: 'Keep help text plain in tests, and make release-check run the tests as CI does'
status: done
priority: 1
created: 2026-12-18
updated: 2026-12-18
depends_on: []
tags: [tests, release]
ac:
  - id: ac-1
    text: 'With `CI` and `GITHUB_ACTIONS` set as GitHub Actions sets them, every fmql and fmql-semantic test passes, the 16 that look for `--fast` and `--strict` in a command''s help included.'
    state: done
  - id: ac-2
    text: 'Help text in the tests is plain whichever of `GITHUB_ACTIONS`, `FORCE_COLOR` and `PY_COLORS` is set.'
    state: done
  - id: ac-3
    text: 'fmql''s help looks as it does today, in a terminal and on CI.'
    state: done
  - id: ac-4
    text: '`make release-check` runs each package''s tests with `CI` and `GITHUB_ACTIONS` set, so a test that fails only on CI fails the check.'
    state: done
  - id: ac-5
    text: 'The release-check tests find that it runs the package''s tests with those variables set.'
    state: done
  - id: ac-6
    text: '`docs/monorepo.md` says that `make release-check` runs the tests as CI does.'
    state: done
runs:
  - 20261218T205104Z-0066-keep-help-text-plain-in-tests-and-make-release-check-run
---

# Keep help text plain in tests, and make release-check run the tests as CI does

## Goal

On GitHub Actions, Typer styles a command's help, and its escape codes split option names. So 16 tests that look for `--fast` and `--strict` in help fail on CI, while they pass on a developer's machine and in `make release-check`. CI failed on `main` after the 0.4.0 push, and the `core-v0.4.0` publish stops at the same tests. Make the tests pass on CI, and make `make release-check` catch such a failure before a tag is pushed.

## Notes

- Typer decides once whether to style help, when it first formats help, from `GITHUB_ACTIONS`, `FORCE_COLOR`, `PY_COLORS` and `_TYPER_FORCE_DISABLE_TERMINAL`. A setting changed after that is ignored.
- Setting `CI=true GITHUB_ACTIONS=true` before `pytest` in `packages/fmql` reproduces the 16 failures.

## Decisions

- [x] `make release-check` runs the tests with the variables GitHub Actions sets, so it catches what fails only on CI.

## Report

- ac-1: An autouse fixture `_plain_help` in `packages/fmql/tests/conftest.py` and `packages/fmql-semantic/tests/conftest.py` sets `typer.rich_utils.FORCE_TERMINAL = False` for every test. Before it, `CI=true GITHUB_ACTIONS=true uv run pytest tests/cli/test_fast_option.py::test_every_command_that_reads_or_writes_files_takes_fast tests/cli/test_strict_option.py::test_every_command_that_reads_files_takes_strict` in `packages/fmql` gave 16 failed. With it, the same run passes, and `env CI=true GITHUB_ACTIONS=true make test` passes: fmql 1417 passed, fmql-semantic 123 passed, scripts 28 passed.
- ac-2: New `test_help_is_plain` (no escape code in `query --help` or `index --help`, and the option's name is there) and `test_help_is_plain_whichever_variable_would_style_it`, which runs it in a new pytest with `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` set, in `packages/fmql/tests/cli/test_plain_help.py` and `packages/fmql-semantic/tests/test_plain_help.py`. They pass with `CI=true GITHUB_ACTIONS=true` set, and under `--cov` as CI runs them. With the fixture's line replaced by `pass`, the three child-run cases fail in each package.
- ac-3: No change under `packages/*/src` (`git diff -- packages/*/src` is empty): the fix lives in the tests' conftests only. `fmql query --help` still has escape codes with `GITHUB_ACTIONS=true` and in a terminal (`script -q /dev/null`), and has none when piped.
- ac-4: `scripts/release_check.py` runs the tests step as `env CI=true GITHUB_ACTIONS=true make test` (`AS_ON_CI`), and the step's title says so. `make test` runs every package's tests, and `make help` describes release-check's tests as run "as CI runs them". ADR 0037 records the choice.
- ac-5: New `test_tests_run_with_the_variables_github_actions_sets` in `scripts/tests/test_release_check.py`, for fmql and fmql-semantic: with `CI` and `GITHUB_ACTIONS` unset, it takes the command that release_check runs for the tests and runs what comes before `make test` with a Python that prints the two variables, which shows `true true`. `test_check_stops_at_the_first_failure_and_says_what_failed[tests]` now expects the prefixed command. Both pass. With the old `["make", "test"]` back, the new test fails (`['None', 'None'] == ['true', 'true']`).
- ac-6: `docs/monorepo.md`, release step 3, now says that `make release-check` runs the tests as CI does, with `CI` and `GITHUB_ACTIONS` set to `true` as GitHub Actions sets them, so a test that fails only on CI fails the check. The CI section says how the tests keep help plain (ADR 0037).
