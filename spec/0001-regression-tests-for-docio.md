---
id: '0001'
title: Regression tests for docio
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'A test calls `fmql.parse` on frontmatter that is valid YAML but a sequence (`---\n- a\n- b\n---\nbody\n`) and asserts `ParseError` with a message starting `frontmatter must be a YAML mapping, got `, once on the round-trip path and once with `fast=True`, pinning the type name each path gives now (the round-trip loader returns a ruamel sequence type, the fast path a `list`).'
    state: open
  - id: ac-2
    text: 'A test does the same for a scalar frontmatter (`---\nhello\n---\n`, type `str`) on both paths, and for `fmql.parse_file` on such a file written under `tmp_path`.'
    state: open
  - id: ac-3
    text: 'A test builds a `Workspace` over a `tmp_path` folder holding one file with non-mapping frontmatter and one valid file, and asserts (with `pytest.warns`) a `skipped <pid>: frontmatter must be a YAML mapping` warning for the first, that it is not in `ws.packets`, and that the valid file is.'
    state: open
  - id: ac-4
    text: 'A CLI test runs `fmql serialize <file>` through `CliRunner` on a file with non-mapping frontmatter and asserts exit code 2 and `error: frontmatter must be a YAML mapping` on stderr.'
    state: open
  - id: ac-5
    text: 'The new tests are plain `def test_<behaviour>()` functions in `packages/fmql/tests/test_parser.py`, `packages/fmql/tests/test_workspace.py` and `packages/fmql/tests/cli/test_serialize_cmd.py`; they call only `fmql.parse`, `fmql.parse_file`, `Workspace` and the `fmql` command, use inline text and `tmp_path`, and read no clock, randomness or network.'
    state: open
  - id: ac-6
    text: '`make test` and `make lint` pass from the repository root, and no file under `packages/fmql/src/` changed.'
    state: open
---

# Regression tests for docio

## Goal

Pin the one `docio` contract no test covers: frontmatter that is valid YAML but not a mapping is a `ParseError`, and a scan skips the file.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `docio`: the contract "`docio` ↔ disk", parse errors. `packages/fmql/tests/test_parser.py::test_invalid_yaml_raises` covers only YAML that does not parse.
- The contract, from `.wanda/architecture/architecture.md` ("Contracts" → "Documents and workspace"): frontmatter that is not a YAML mapping raises `ParseError`; `workspace` → `docio`: a `ParseError` or `OSError` skips the file with a warning.
- The code: `packages/fmql/src/fmql/parser.py`, `_load_yaml` (around line 34). It raises `ParseError(f"frontmatter must be a YAML mapping, got {type(data).__name__}")` after `load_round_trip` or `load_fast`. The round-trip loader (ruamel) returns a `CommentedSeq` for a sequence and the fast path a `list`, so the type name in the message differs between the two paths: pin what each gives, do not change it.
- `fmql serialize` (`packages/fmql/src/fmql/cli/cmd_serialize.py`) catches `FmqlError` and `OSError` and exits 2 with `error: <message>`.
- Everything else in `docio` (round trip, fast path, `{header, body}`) is covered; see `tests.md` "Tests per component" → `docio`.
- Test conventions (`tests.md`, "Frameworks"): pytest, plain functions, no test classes; CLI tests drive `fmql.cli.main.app` through `typer.testing.CliRunner`; the `make_workspace` fixture in `packages/fmql/tests/conftest.py` writes workspaces under `tmp_path`.
- This spec adds tests only. If a test shows a behaviour that looks wrong, test it as it is now, with a comment naming the problem, and leave the code alone.
