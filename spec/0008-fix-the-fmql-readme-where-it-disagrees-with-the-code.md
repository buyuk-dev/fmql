---
$schema: wanda-ide/spec/1
id: '0008'
title: 'Fix the fmql README where it disagrees with the code'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The README''s setup commands for working from source work at the repository root, such as `uv sync --group dev`.'
    state: open
  - id: ac-2
    text: 'The README no longer gives `pip install -e ''.[dev]''` or `uv sync --extra dev`.'
    state: open
  - id: ac-3
    text: 'The README says that a relative path read on stdin, as by `fmql query -`, is taken from the workspace root.'
    state: open
  - id: ac-4
    text: 'The README says that a relative path given to `fmql serialize -w` is taken from the current folder.'
    state: open
  - id: ac-5
    text: 'The editing example uses `today+0d`, not `today()`.'
    state: open
  - id: ac-6
    text: 'Every Cypher query in the README''s code blocks parses.'
    state: open
  - id: ac-7
    text: 'The README says that `+` with a missing or null value on either side gives null.'
    state: open
  - id: ac-8
    text: 'The README''s example says that `SET t.tags = t.tags + "x"` on a document with no tags writes an empty `tags`.'
    state: open
  - id: ac-9
    text: 'The README says that only two values of mismatched types are an error for that document.'
    state: open
  - id: ac-10
    text: 'The README''s section on folder links says that a link to a folder with no index file gives the `directory_no_index` warning.'
    state: open
  - id: ac-11
    text: 'The README says that fmql writes YAML with a mapping indent of 2, a sequence indent of 4 and a dash offset of 2.'
    state: open
  - id: ac-12
    text: 'The README''s CLI table lists every command that `fmql --help` shows, `fmql version` included.'
    state: open
  - id: ac-13
    text: 'The hero image''s alt text describes what it shows: a task file opened with `bat`, a semantic `fmql search` picked from with `fzf`, an `fmql update` that adds a tag, with its diff and prompt, and then `git diff`.'
    state: open
  - id: ac-14
    text: 'Only the README changes.'
    state: open
---

# Fix the fmql README where it disagrees with the code

## Goal

The fmql README, which is also the root README and the PyPI page, is wrong in eight places that the code settles. Fix them.

## Notes

The root README is a link to `packages/fmql/README.md`, which is also the PyPI page.
