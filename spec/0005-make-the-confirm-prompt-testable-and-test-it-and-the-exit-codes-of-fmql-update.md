---
$schema: wanda-ide/spec/1
id: '0005'
title: 'Make the confirm prompt testable, and test it and the exit codes of fmql update'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'The confirm prompt reads the terminal through a path that a test can replace.'
    state: open
  - id: ac-2
    text: 'Users see no change: the same prompt, the same answers accepted, and the same error when there is no terminal.'
    state: open
  - id: ac-3
    text: 'No test opens the real terminal.'
    state: open
  - id: ac-4
    text: 'Without `--yes` or `--dry-run`, `fmql update` prints the diff and asks `Apply these changes? [y/N]`.'
    state: open
  - id: ac-5
    text: 'Answering `y` writes the file and exits with code 0.'
    state: open
  - id: ac-6
    text: 'Answering `n` prints `aborted.`, leaves the file unchanged and exits with code 2.'
    state: open
  - id: ac-7
    text: 'With no terminal, it prints the error that says to use `--yes`, then `aborted.`, and exits with code 2.'
    state: open
  - id: ac-8
    text: 'A test runs `fmql update --yes` with a change that fails on every file, and finds exit code 1, an error line for each file, a summary that counts them as skipped, and no file changed.'
    state: open
  - id: ac-9
    text: 'Apart from the confirm prompt''s terminal path, only test files change.'
    state: open
---

# Make the confirm prompt testable, and test it and the exit codes of fmql update

## Goal

The confirm prompt opens the terminal directly, so a test that reaches it waits for input, and in CI it fails. Make the terminal's path replaceable, then pin the answers to the prompt and the exit codes of `fmql update`.
