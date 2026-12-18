---
id: 0037
title: The tests keep help plain, and make release-check runs them as CI does
status: accepted
date: 2026-12-18
context_task: 0066
---

## Context

Typer styles a command's help, and its error messages, when it finds `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` set, even when the output is not a terminal. GitHub Actions sets `GITHUB_ACTIONS` in every job, so on CI the help that `CliRunner` captures is full of escape codes, and they split option names: the 16 tests that look for `--fast` and `--strict` in a command's help failed on `main` after the 0.4.0 push, and the `core-v0.4.0` publish stopped at them. They passed on a developer's machine and in `make release-check`, which ran `make test` without those variables.

Typer reads the variables once, when `typer.rich_utils` is first imported (when it first formats help or an error), into the module's `FORCE_TERMINAL`; `_TYPER_FORCE_DISABLE_TERMINAL` sets it to `False`. Each console it makes reads `FORCE_TERMINAL` again.

## Decision

- **The tests keep help plain; fmql's help is left as it is.** An autouse fixture, `_plain_help`, in `packages/fmql/tests/conftest.py` and `packages/fmql-semantic/tests/conftest.py`, sets `typer.rich_utils.FORCE_TERMINAL` to `False` for every test. Users still get styled help in a terminal and on CI.
  - Not by setting `_TYPER_FORCE_DISABLE_TERMINAL`, or clearing the three variables, in the conftest: they only count when set before Typer first reads them, so whether they work depends on what has imported `typer.rich_utils` by then. Setting what Typer decided works whenever it decided.
  - Not by stripping escape codes (`click.unstyle`) in the tests that look at help: every new test that does would need it, and the first to forget fails only on CI.
  - `FORCE_TERMINAL` is not part of Typer's documented API. If a Typer release renames it, `monkeypatch.setattr` fails every test, loudly and on every machine, rather than letting the styling come back unnoticed.
- **Each package tests this in a new pytest run with each variable set.** `test_help_is_plain_whichever_variable_would_style_it` runs `test_help_is_plain` in a child pytest with `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` set, since only a run that sees the variable from the start shows what Typer would do with it.
- **`make release-check` runs the tests as CI does.** It runs `env CI=true GITHUB_ACTIONS=true make test`, setting the two variables as GitHub Actions sets them, so a test that fails only on CI fails the check before a tag is pushed. The prefix shows in the command the check prints. `make test` itself keeps running in the caller's environment.

## Consequences

- The tests pass on GitHub Actions and in a terminal that sets `FORCE_COLOR` or `PY_COLORS`.
- No test sees styled help. A test that wants to check the styling has to undo the fixture.
- `make release-check` catches a failure that depends on `CI` or `GITHUB_ACTIONS`. It does not catch one that depends on anything else that differs on CI, such as the operating system or the Python version.
