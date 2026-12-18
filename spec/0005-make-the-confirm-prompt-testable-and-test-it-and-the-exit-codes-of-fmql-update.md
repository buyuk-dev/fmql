---
$schema: wanda-ide/spec/1
id: '0005'
title: 'Make the confirm prompt testable, and test it and the exit codes of fmql update'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'The confirm prompt reads the terminal through a path that a test can replace.'
    state: done
  - id: ac-2
    text: 'Users see no change: the same prompt, the same answers accepted, and the same error when there is no terminal.'
    state: done
  - id: ac-3
    text: 'No test opens the real terminal.'
    state: done
  - id: ac-4
    text: 'Without `--yes` or `--dry-run`, `fmql update` prints the diff and asks `Apply these changes? [y/N]`.'
    state: done
  - id: ac-5
    text: 'Answering `y` writes the file and exits with code 0.'
    state: done
  - id: ac-6
    text: 'Answering `n` prints `aborted.`, leaves the file unchanged and exits with code 2.'
    state: done
  - id: ac-7
    text: 'With no terminal, it prints the error that says to use `--yes`, then `aborted.`, and exits with code 2.'
    state: done
  - id: ac-8
    text: 'A test runs `fmql update --yes` with a change that fails on every file, and finds exit code 1, an error line for each file, a summary that counts them as skipped, and no file changed.'
    state: done
  - id: ac-9
    text: 'Apart from the confirm prompt''s terminal path, only test files change.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Make the confirm prompt testable, and test it and the exit codes of fmql update

## Goal

The confirm prompt opens the terminal directly, so a test that reaches it waits for input, and in CI it fails. Make the terminal's path replaceable, then pin the answers to the prompt and the exit codes of `fmql update`.

## Report

- ac-1: `confirm_prompt` (packages/fmql/src/fmql/cli/_run.py) now opens the module-level `TTY_PATH` (default `/dev/tty`) at call time; tests point it at a file through the `tty_answer` fixture (packages/fmql/tests/cli/conftest.py). Design in docs/decisions/0022-confirm-prompt-reads-a-replaceable-terminal-path.md. packages/fmql/tests/cli/test_confirm_prompt.py passes; on the old source every one of its tests errors (no `TTY_PATH`).
- ac-2: Only the opened path changed. packages/fmql/tests/cli/test_confirm_prompt.py pins the same message on stderr, `y`/`Y`/`yes`/`  YES  ` accepted, `n`/`no`/empty/`yep`/`y es` refused, `error: no terminal for confirmation; use --yes` when the path cannot be opened, and `/dev/tty` as the default (test_prompt_reads_the_real_terminal_outside_tests).
- ac-3: The autouse `_no_real_terminal` fixture in packages/fmql/tests/conftest.py points `TTY_PATH` at a missing path for every fmql test, so a test that reaches the prompt gets the no-terminal answer at once. `grep` finds no other `/dev/tty` in tests; tests/test_query_edits.py patches `confirm_prompt` itself, and fmql-semantic tests never reach the prompt.
- ac-4: packages/fmql/tests/cli/test_update_cmd.py::test_update_prints_the_diff_and_asks: stdout has the `-status: todo`/`+status: done` diff of a.md and b.md, stderr starts with `Apply these changes? [y/N] `.
- ac-5: packages/fmql/tests/cli/test_update_cmd.py::test_update_answered_yes_writes_and_exits_0: both files rewritten, exit 0, stderr is the prompt then `2 changed, 0 skipped (error), 0 no-op`.
- ac-6: packages/fmql/tests/cli/test_update_cmd.py::test_update_answered_no_aborts_and_exits_2: stderr is the prompt then `aborted.`, exit 2, files byte-for-byte unchanged.
- ac-7: packages/fmql/tests/cli/test_update_cmd.py::test_update_without_a_terminal_says_to_use_yes_and_exits_2: stderr is exactly `error: no terminal for confirmation; use --yes` then `aborted.`, exit 2, files unchanged.
- ac-8: packages/fmql/tests/cli/test_update_cmd.py::test_update_yes_failing_on_every_file_exits_1: `update --yes 'MATCH (t) SET t.status += "x"'` on two scalar `status` fields exits 1 with `!! a.md: cannot append to non-list field 'status' (type: str)`, the same for b.md, and `0 changed, 2 skipped (error), 0 no-op`; no file changed.
- ac-9: The only source change of this task is `TTY_PATH` and `open(TTY_PATH)` in _run.py (`git diff packages/fmql/src`); the rest is tests and fixtures (tests/conftest.py, tests/cli/conftest.py, tests/cli/test_confirm_prompt.py, tests/cli/test_update_cmd.py), plus ADR 0022 that records the design. The cmd_update.py and _coerce.py changes belong to task 0033.
