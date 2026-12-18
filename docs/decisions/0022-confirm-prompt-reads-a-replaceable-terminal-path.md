---
id: 0022
title: The confirm prompt reads a terminal path that tests replace
status: accepted
created: 2026-12-18
updated: 2026-12-18
related: [task 0005]
---

## Context

`fmql update` and `fmql query ... SET` ask `Apply these changes? [y/N]` before
they write. The prompt (`fmql.cli._run.confirm_prompt`) opens `/dev/tty`
itself rather than reading stdin, because stdin may carry the packet ids of
`fmql update ... -`. A test that reached the prompt therefore read the real
terminal: on a developer's machine it waited for input, and in CI, with no
terminal, it always took the "no terminal" branch. The answers, and the exit
codes that follow from them, could not be tested.

The options were: (a) pass a reader into `confirm_prompt` and through
`run_plan` and `EditPlan.apply`; (b) read stdin when it is not a terminal;
(c) keep reading a terminal, but from a module-level path a test can replace.

(a) adds a parameter to three signatures that only tests would use. (b)
changes what users see: a piped `fmql update` would read its answer from the
pipe, which also clashes with `-`.

## Decision

`fmql.cli._run.TTY_PATH` holds the path the prompt opens, `/dev/tty`.
`confirm_prompt` opens `TTY_PATH` at call time; nothing else about the prompt
changes: the same message on stderr, `y`/`yes` (any case, surrounding space
ignored) accepted, and the same `error: no terminal for confirmation; use
--yes` when the path cannot be opened.

Tests never open the real terminal: an autouse fixture in
`packages/fmql/tests/conftest.py` points `TTY_PATH` at a path that does not
exist, so a test that reaches the prompt by mistake gets the "no terminal"
answer at once instead of waiting. A test that answers the prompt points
`TTY_PATH` at a file holding the answer (the `tty_answer` fixture in
`packages/fmql/tests/cli/conftest.py`).

## Consequences

- The prompt, its answers and the exit codes of `fmql update` (0 applied,
  2 aborted, 1 all files errored) are tested without a terminal.
- A new test that reaches the prompt behaves the same on every machine.
- `TTY_PATH` is module state: code that wants another terminal source must
  patch it, as tests do; it is not a public option.
