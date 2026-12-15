---
id: '0003'
title: Regression tests for the query API
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'Tests call `Query(ws).where(...).rename(old=''new'')` and `Query(ws).where(...).toggle(''flag'')`, assert the `EditPlan` they return (`summary()`, `preview_diff()`), apply it with `confirm=False`, and assert the files on disk: the key renamed in place with its value, and a bool flipped. They also pin the per-file outcomes: a packet without the field is a no-op for `rename`, a rename onto an existing key is an error (`rename target already exists: <new>`), and toggling an absent or non-bool field is an error (`cannot toggle absent field` / `cannot toggle non-bool field`), each leaving that file unchanged.'
    state: open
  - id: ac-2
    text: 'Tests call `Query.where_expr` with an `ExprNode` tree built from `PredNode`, `AndNode`, `OrNode` and `NotNode`, and `Query.order_by_keys` with a tuple of `OrderKey`s (two keys, one descending, with `nulls` set), and assert the ids returned.'
    state: open
  - id: ac-3
    text: 'Tests cover the `where` operators `gte`, `lte` and `not` (`field__gte=`, `field__lte=`, `field__not=`): the boundary value matches `gte`/`lte`; values of another YAML type and missing fields match neither; and `not` gives the same ids as `ne`, missing fields included.'
    state: open
  - id: ac-4
    text: 'Tests freeze the clock by monkeypatching `fmql.dates.now` and `fmql.dates.today` (which `resolve_sentinel` looks up by name) and assert `resolve_sentinel` for `now+30s`, `now-5m`, `now+2h` and `now-1d` against the frozen value, and for `today+1h`, pinning what it gives now: a `datetime` at UTC midnight of the local date plus one hour. No test compares against the real clock.'
    state: open
  - id: ac-5
    text: 'A test calls `EditPlan.apply(confirm=True)` with no `confirm_fn`, after monkeypatching `fmql.cli._run.confirm_prompt`, and asserts that the stand-in was called once and that a `True` answer writes the files while a `False` answer leaves them unchanged and returns an `ApplyReport` with `aborted=True`. No test opens `/dev/tty`.'
    state: open
  - id: ac-6
    text: 'A test calls `EditPlan.apply(confirm=True, confirm_fn=..., preview_out=...)` and asserts that `preview_out` received the `preview()` text before `confirm_fn` was called, and that neither is called when the plan has no changes.'
    state: open
  - id: ac-7
    text: 'Tests of the contract `query` → `search` use a fake indexed backend registered with `monkeypatch.setattr(registry, ''_cache'', {...})` (as `packages/fmql/tests/test_search.py` does) and assert: `Query.search(text, index=..., location=''LOC'')` passes `''LOC''` to `query` and does not call `default_location`; `k` equals `len(ws.packets)` (and `1` on an empty workspace); hits returned out of packet-id order and with differing scores come back from `ids()` in packet-id order; and a hit naming no packet in the workspace is dropped.'
    state: open
  - id: ac-8
    text: 'The new tests are plain `def test_<behaviour>()` functions in `packages/fmql/tests/test_query.py`, `test_filters.py`, `test_dates.py`, `test_edits_plan.py` and `test_search.py`, built on `make_workspace` or `tmp_path`, with no real clock, randomness or network.'
    state: open
  - id: ac-9
    text: '`make test` and `make lint` pass from the repository root, and no file under `packages/fmql/src/` changed.'
    state: open
---

# Regression tests for the query API

## Goal

Pin the parts of the `query` component's interface and its contract with `search` that no test exercises.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `query`:
  - `Query.rename(...)` and `Query.toggle(...)`: only `plan_rename`/`plan_toggle` are tested;
  - `Query.where_expr(...)` and `Query.order_by_keys(...)`;
  - `Query.search(..., location=...)` with an explicit location (only `default_location` is tested);
  - the `where` operators `gte`, `lte` and `not`;
  - `EditPlan.apply(confirm=True)` without `confirm_fn`, and `apply(preview_out=...)`;
  - `dates.resolve_sentinel` with the units `s`, `m`, `h` and the `now` base: only `d` and `w` on `today` are resolved in a test;
  - the contract `query` → `search`: `k = len(workspace)` is recorded but not asserted by `test_search.py::test_query_search_indexed_with_default_location`, and no test returns hits out of packet-id order.
- Where the code is (`packages/fmql/src/fmql/`):
  - `query.py`: `where_expr` (around line 128), `search` (146), `order_by_keys` (188), `_execute` (196), `rename` (255), `toggle` (265). In `_execute`, `k = len(self.workspace.packets) or 1`, and the hits only narrow the sorted id list (`ids = [pid for pid in ids if pid in hits]`).
  - `filters.py`: `_OPS` around line 230; `"not"` is the same function as `"ne"`.
  - `edits.py`: `EditPlan.apply` (around line 262). With `confirm=True` and changes, it calls `preview_out(self.preview())`, then `confirm_fn("Apply these changes? [y/N] ")` or, with no `confirm_fn`, `fmql.cli._run.confirm_prompt()` imported inside the method, so monkeypatching `fmql.cli._run.confirm_prompt` reaches it.
  - `dates.py`: `resolve_sentinel` calls the module functions `today()` and `now()`; for `s`/`m`/`h` on a date base it builds `datetime.combine(value, datetime.min.time(), tzinfo=timezone.utc)`, so `today+1h` is UTC midnight of the local date plus an hour. Pin that; if it looks wrong, say so in a comment and leave the code alone.
- Contracts, from `.wanda/architecture/architecture.md` ("Contracts" → "Query, Cypher and edits"): `Query.search()` calls `get_backend(index)` with `k = len(workspace)`; an indexed backend gets `location` or `default_location(ws)`; hits only narrow the id set, results stay in packet-id order, and scores are dropped. Applying a plan: `apply(confirm=True)` with no `confirm_fn` calls `confirm_prompt`, which reads `/dev/tty`; a library caller passes `confirm=False` or its own `confirm_fn`.
- The real `confirm_prompt` opens `/dev/tty`; on a machine with a terminal a test that reaches it waits for input. Always replace it.
- Test conventions (`tests.md`, "Frameworks"): pytest, plain functions, fakes and `monkeypatch` rather than mocks, `make_workspace` in `packages/fmql/tests/conftest.py`; an autouse fixture there clears the search-backend registry cache around each test.
