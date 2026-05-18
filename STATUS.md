---
session_id: 8a69d953-0b1c-4f71-8e9c-d4183b4d8fb9
task_id: '0007'
branch: feature/describe-on-resolver-mismatch
phase: done
started: '2026-05-18T19:47:44Z'
---
Task **0007 — Surface `fmql describe` output on resolver mismatch** finalized.

Branch: `feature/describe-on-resolver-mismatch`. Plan: `~/.claude/plans/get-started-on-task-pure-otter.md`. ADR: [`docs/decisions/0018-subgraph-emits-resolver-warnings-unconditionally.md`](docs/decisions/0018-subgraph-emits-resolver-warnings-unconditionally.md).

## Outcome

- **`packages/fmql/src/fmql/diagnostics.py`** — `FieldMismatch` gained two fields with defaults: `observed_kind: Optional[str] = None` (uniform inner-element type name like `"int"`/`"str"`, or `"mixed"` when inner types diverge) and `observed_in_list: bool = False` (True iff any populated packet's raw value was list/tuple-shaped). `diagnose_field` already tracked `first_kind`/`kinds_uniform`; added a `saw_list` flag that flips True whenever the raw value is a list/tuple, and threads both into the constructor. `format_warning` now inserts an `  observed as list[int] in N packet(s)` (or `int` for scalar, `list[mixed]` for divergent inner types) line right after the header, before `sample:`. Reuses the already-collected single-pass data — no second workspace scan.

- **`packages/fmql/src/fmql/cli/cmd_subgraph.py`** — dropped the `--diagnose: bool` parameter; switched the import from `maybe_emit_warnings` to `emit_resolver_warnings` and call it unconditionally. `subgraph`'s whole purpose is edge traversal, so silent mismatches defeated the command's job; ADR 0018 captures the rationale and rejects the no-op / hidden-flag alternatives. `query` and `update` keep the existing `--diagnose` opt-in unchanged.

- **`packages/fmql/src/fmql/cli/main.py`** — added an `epilog=` to the top-level `typer.Typer(...)` pointing users at `fmql describe -w <workspace>` as the canonical way to inspect frontmatter fields and value types. Verified against the installed Typer 0.12+ source (`typer/main.py:297` shows `epilog` is a supported parameter).

- **README** (`packages/fmql/README.md`) — three edits: (1) the `--diagnose` flag row at line 127 now scopes the flag to `query` and notes `subgraph` emits unconditionally; (2) the resolver-mismatch paragraph at line 372 calls out the inline `observed as list[int] in 17 packets` summary, the unconditional-on-subgraph behavior, and points at `fmql describe` as the standalone equivalent; (3) the `Aggregation & describe` section at line 578 reframes `describe` as "the canonical way to introspect what's in a workspace" with a cross-link to the resolver-mismatch flow.

- **ADR 0018 (`docs/decisions/0018-subgraph-emits-resolver-warnings-unconditionally.md`)** — three decisions captured: (1) `subgraph` emits resolver-mismatch warnings unconditionally, dropping the `--diagnose` flag; (2) `query` and `update` keep the existing opt-in; (3) the new `observed as ...` summary rides on the existing warning shape, not a separate channel. Four alternatives considered (no-op flag, hidden flag, split helper for resolver-only emission, default-True with explicit opt-out) — all rejected with rationale.

- **Tests:**
  - `tests/test_diagnostics.py` (+2 parametrized tests, 6 instances): three shared workspace specs (`_LIST_INT_SPEC`, `_SCALAR_INT_SPEC`, `_MIXED_LIST_SPEC`) drive `test_field_mismatch_observed_shape` (pins `observed_kind`/`observed_in_list`) and `test_format_warning_includes_observed_as_line` (pins the `observed as ...` substring). Each parametrize block has three cases with explicit `ids=["list_of_int", "scalar_int", "mixed_list"]`.
  - `tests/cli/test_subgraph_cmd.py` (−2 tests, +1 assertion): removed `test_subgraph_no_diagnose_flag_is_silent` and `test_subgraph_diagnose_via_workspace_md` (both encoded the old gated behavior that no longer exists); `test_subgraph_resolver_mismatch_emits_warning` now invokes without `--diagnose` and adds an `"observed as" in result.stderr` assertion to pin the new summary line; `test_subgraph_warning_fires_on_partial_mismatch_with_nonempty_edges` drops the now-rejected `--diagnose` flag while keeping its behavioral assertions.
  - Existing `test_format_warning_includes_sample_and_fix` stays green — the warning still starts with `warning:` and still contains `sample:`, `fmql:`, and `depends_on: id`.

- **Workflow housekeeping:** archived prior STATUS body (task 0035 outcome) to `docs/changelog/0016.md`; flipped task 0007 to `in-progress` with today's date (2026-05-18).

## Notes

- **CLI break on `subgraph` is small and visible.** Scripts passing `--diagnose` to `subgraph` will fail with Typer's "no such option" error. The behavior they were after (warnings emitted) is now the default. No deprecation period: a no-op flag would clutter `--help` for everyone forever; the fix on the user side is to drop one flag. Captured as a consequence in ADR 0018.

- **`emit_resolver_warnings` bundles three channels (resolver / wikilink / markdown-link), all three now unconditional on `subgraph`.** Acceptable per ADR 0018: subgraph traverses references, so unresolved wikilinks and markdown links in the seed set are squarely on-topic. Users debugging "why no edges?" want every channel's signal at once.

- **`observed_kind = "mixed"` covers two cases.** When `kinds_uniform` is False (e.g. `[1, "nope"]` — different inner types) and when `first_kind` is `None` (no unresolved items collected — shouldn't happen if `populated_packets > 0` and `resolved_values < total_values`, but the default-empty fallthrough is safe). The format line reads `list[mixed]` or `mixed` per the outer shape.

- **Type observation reuses `diagnose_field`'s existing single-pass scan rather than calling `describe(ws)`.** `describe(ws)` would be a second full workspace scan (it builds the WorkspaceStats for every field, not just the one we care about) and would gate type information behind a separate code path. The shared `type_name()` helper means the type strings (`int`, `str`, `list`, …) are identical to what `fmql describe` emits — so cross-referencing them is trivially consistent.

- **Out of scope (deferred / not needed):**
  - Enumerating all built-in resolver names (`resolvers tried: id, slug, path`) in the warning. The current code tries exactly one resolver (the bound one); listing siblings would either misrepresent ("tried" implies "attempted and failed") or duplicate what `fmql --help` already shows. The task example phrasing was illustrative.
  - A `--no-diagnose` escape hatch for `subgraph`. The scan is cheap relative to the traversal itself; if real workloads ever surface latency, a per-field opt-out (`--skip-diagnose blocked_by`) is the right shape — not restoring the all-or-nothing flag.
  - Subcommand-level epilogs. The top-level `fmql --help` is the front door; subcommand epilogs would duplicate without adding value.

## Verification

- `make format` — reformatted `packages/fmql/src/fmql/diagnostics.py` (line-wrapping inside `format_warning`'s ternary) and `packages/fmql/tests/test_diagnostics.py` (consolidated import grouping); rerun clean.
- `make lint` — clean first pass (ruff + black --check).
- `make test` — `fmql` 817 passed (was 810 on `main`; +7 = 6 parametrized instances across 2 new test functions, plus 1 new assertion folded into `test_subgraph_resolver_mismatch_emits_warning`). `fmql-semantic` 56 passed.
