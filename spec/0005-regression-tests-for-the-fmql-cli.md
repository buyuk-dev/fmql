---
id: '0005'
title: Regression tests for the fmql CLI
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: '`fmql.cli._run.confirm_prompt` reads the terminal from a module-level name (for example `TTY_PATH = "/dev/tty"`) that a test can monkeypatch, with no change for users: the same prompt text on stderr, the same answers accepted (`y`/`yes`, any case), the same `error: no terminal for confirmation; use --yes` when the terminal cannot be opened. This is the only change under `packages/fmql/src/`, and no test opens the real `/dev/tty`.'
    state: open
  - id: ac-2
    text: 'CLI tests of the confirm flow, with `TTY_PATH` pointed at a temporary file or a missing path, assert for `fmql update ''<SET query>''` (no `--yes`, no `--dry-run`): the diff on stdout and `Apply these changes? [y/N] ` on stderr; a `y` answer writes the file and exits 0; an `n` answer prints `aborted.`, leaves the file unchanged and exits 2; a missing terminal prints `error: no terminal for confirmation; use --yes` then `aborted.` and exits 2.'
    state: open
  - id: ac-3
    text: 'A CLI test asserts exit code 1 when every file in an edit plan errors (for example `SET n.x = n.title + 1` on packets whose `title` is a string, with `--yes`): the `!! <pid>: <msg>` lines on stderr, the summary `0 changed, N skipped (error), 0 no-op`, and no file changed.'
    state: open
  - id: ac-4
    text: 'Tests of a successful `fmql index` use a fake indexed backend that records its calls and returns `IndexStats` with a fixed non-zero `elapsed_seconds`, registered with `monkeypatch.setattr(registry, ''_cache'', {...})`, and assert: the call order `default_location` (only without `--out`), `parse_location`, `build`; the packets passed are those of `--filter` (or all), sorted by id; `--field` repeated becomes `options["fields"]` as a list; `--force` becomes `options["force"] = True`; `--option` values arrive coerced; the text output is the five lines `indexed N packet(s)`, `skipped N packet(s)`, `removed N packet(s)`, `elapsed N.NNNs`, `location <loc>`; and `--format json` prints the `IndexStats` fields plus `location`.'
    state: open
  - id: ac-5
    text: 'Tests of `fmql index` errors assert exit code 2 and the `error:` line for: no `--out` and a backend whose `default_location` returns `None` (`has no default location; pass --out explicitly`); a `ValueError` from `parse_location`; and a `ValueError` from `build`.'
    state: open
  - id: ac-6
    text: 'Tests of `fmql search` with the fake indexed backend assert: `--index LOC` passes `LOC` and the `-k` value to `query(text, location, k=, options=)`; with only `-w`, the location is the backend''s `default_location` of that workspace; with neither, exit 2 and `error: backend ''<name>'' is indexed; pass --index LOCATION or --workspace …`; and the `paths`, `rows` (`<id>\t<score, 6 decimals>\t<snippet>`) and `json` outputs of the hits it returns.'
    state: open
  - id: ac-7
    text: 'Tests drive `--option KEY=VALUE` through `fmql search` with the recording fake backend and assert the coerced values: `''x''` and `"x"` become the text `x`; `true`/`FALSE` become bools; `null`/`none` become `None`; `42`, `-3` and `1.5` become int and float; `2024-01-31` becomes a `date`; other text stays a string; `=v` fails with `empty key`; and a value starting with `[` or `{` exits 2 with the current message, which names a `:=` syntax no option accepts (pinned with a comment naming that known bug, `.wanda/architecture/design.md`, "Words that are out of date").'
    state: open
  - id: ac-8
    text: 'A test runs `fmql query ''<single-variable RETURN>'' --search TEXT --index <fake indexed backend> --index-location LOC` and asserts that the backend received `LOC`.'
    state: open
  - id: ac-9
    text: 'Tests assert that `fmql update --diagnose` prints the resolver `warning:` lines on stderr for a field with unresolved values and that the same command without `--diagnose` prints none; and that `fmql subgraph --follow f1 --follow f2` returns edges of both fields in one document.'
    state: open
  - id: ac-10
    text: 'A test registers a backend whose instantiation or `info()` raises and asserts the `fmql list-backends --format json` row `{"name", "class", "loaded": false, "error": "<Type>: <message>"}` and the text line `<name>\t(unloadable: <Type>: <message>)\t<module:Class>`.'
    state: open
  - id: ac-11
    text: 'Tests set `FMQL_DEBUG` with `monkeypatch.setenv` and assert that `fmql index` and `fmql search` then re-raise (the `CliRunner` result holds the `FmqlError`, and no `error:` line is printed), that without it they print `error: …` and exit 2, and that `fmql query` ignores `FMQL_DEBUG`.'
    state: open
  - id: ac-12
    text: 'Tests pin the known bug that `fmql update` names a removed command: a query with no SET/REMOVE exits 2 with `update requires a SET or REMOVE clause; use ''fmql cypher'' for read-only queries`, and one with RETURN exits 2 with `update does not support RETURN or ORDER BY; use ''fmql cypher'' for projections`, each with a comment that `fmql cypher` was folded into `fmql query` in 0.3.0.'
    state: open
  - id: ac-13
    text: 'The new tests are plain `def test_<behaviour>()` functions under `packages/fmql/tests/cli/` (`test_index_cmd.py`, `test_search_cmd.py`, `test_update_cmd.py`, `test_query_cmd.py`, `test_subgraph_cmd.py`, and new `test_<cli feature>.py` files such as `test_confirm_prompt.py` and `test_exit_codes.py`), driving `fmql.cli.main.app` through `CliRunner` with `tmp_path` workspaces; the fake backend lives in `packages/fmql/tests/cli/conftest.py`; no test reads the real clock, randomness, the network or `/dev/tty`.'
    state: open
  - id: ac-14
    text: '`make test` and `make lint` pass from the repository root.'
    state: open
---

# Regression tests for the fmql CLI

## Goal

Pin the `fmql` command's untested interface and contracts: the confirm prompt and exit codes, successful `fmql index` builds, `fmql search` on indexed backends, `--option` coercion, `FMQL_DEBUG`, and the smaller options no test reaches.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `cli`:
  - `fmql index`: no successful build is tested (`cli/test_index_cmd.py` only rejects a scan backend and an unknown one); `--out`, `--filter`, `--field`, `--force`, `--option`, `--format text|json` and both outputs are untested;
  - the contract "`cli` → indexed backend: `fmql index`" (call order, `BackendKindError` without a location, a backend `ValueError` becoming `error: …` with exit 2);
  - the contract "`cli` → backend: `fmql search`" for indexed backends (`cli/test_search_cmd.py` runs only `grep`);
  - `--option` coercion (`cli/_coerce.py::coerce_value`): only `case_sensitive=true` and a value with no `=` are tested;
  - `fmql query --index-location`, `fmql update --diagnose`, repeated `fmql subgraph --follow`;
  - `fmql list-backends` JSON for a backend that fails to load;
  - exit 1 when every file errors, exit 2 with `aborted.` on a decline, the no-terminal message, and `FMQL_DEBUG` on `index` and `search`. Every CLI test that writes passes `--yes` or `--dry-run`.
- Why ac-1 comes first: `packages/fmql/src/fmql/cli/_run.py` line 65, `confirm_prompt`, opens the literal path `"/dev/tty"`. On a developer's machine a test that reaches it waits for keyboard input; in CI it fails. So the decline and no-terminal paths cannot be tested as the code is. Putting the path in a module-level name is the smallest change that lets a test point it at a file holding `n\n` or at a missing path. `run_plan` (line 77) and `EditPlan.apply` (`packages/fmql/src/fmql/edits.py`, around line 279) both reach `confirm_prompt` through the module, so neither needs to change.
- Exit codes, from `run_plan`'s docstring and `.wanda/architecture/architecture.md` ("Contracts" → "CLI output" → errors and exit codes): 0 success or dry run; 1 every file errored; 2 an `FmqlError`, an abort, or a usage error. `query`/`update` use `cli_guard` (`_run.py` line 125); `index` and `search` use `_handle_cli_error` (`packages/fmql/src/fmql/cli/cmd_index.py` line 77), the only reader of `FMQL_DEBUG`.
- `fmql index`, `fmql search` and `fmql list-backends` are all in `packages/fmql/src/fmql/cli/cmd_index.py`:
  - `--field` is applied with `opts.setdefault("fields", list(field))` and `--force` with `opts.setdefault("force", True)`, so an `--option fields=…` given too wins. Pin it as it is.
  - The text output prints `stats.elapsed_seconds or elapsed`, where `elapsed` is measured with `time.monotonic()`. A fake backend returning a fixed non-zero `elapsed_seconds` keeps the output free of the clock.
  - `list-backends` catches any exception from instantiation or `info()` and reports it per row; entry points that fail to import are dropped earlier by the registry (already tested in `search/test_registry.py`).
- Fake indexed backend: `packages/fmql/tests/test_search.py` (around lines 96–160) registers `_FakeIndexed` with `monkeypatch.setattr(registry, "_cache", {"fake-indexed": _FakeIndexed})`; `get_backend` instantiates the class with no arguments. An autouse fixture in `packages/fmql/tests/conftest.py` clears the registry cache around each test.
- `fmql update --diagnose` calls `maybe_emit_warnings(ws, …, diagnose=diagnose)` (`cmd_update.py` line 72). `fmql update --resolver` is covered by `0002-regression-tests-for-workspace`.
- Known bugs to pin, not fix (`.wanda/architecture/design.md`, "Words that are out of date"): `cmd_update.py` lines 58 and 62 name `fmql cypher`; `_coerce.py` suggests `:=`, which no option accepts. The project has no `xfail` usage, so mark each with a comment naming the bug.
- Test conventions (`tests.md`, "Frameworks"): pytest, plain functions, `CliRunner`, fakes and `monkeypatch`, CLI test files named `test_<command>_cmd.py` or `test_<cli feature>.py`.
