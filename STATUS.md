---
session_id: fd96918a-3978-4acd-ba82-88a9e258aae4
task_id: '0008'
branch: feature/workspace-relative-paths-everywhere
phase: done
started: '2026-05-18T20:16:22Z'
---
Task **0008 — Make every CLI path workspace-relative (args, stdin, outputs)** finalized.

Branch: `feature/workspace-relative-paths-everywhere`. Plan: `~/.claude/plans/get-started-on-task-fluffy-sun.md`. ADR: [`docs/decisions/0019-cli-stdin-dash-reads-packet-ids.md`](docs/decisions/0019-cli-stdin-dash-reads-packet-ids.md).

## Outcome

- **New `packages/fmql/src/fmql/cli/_paths.py`** — `normalize_to_workspace(raw, *, workspace_root, cwd=None)` returns a workspace-relative POSIX string (POSIX form, no `./` prefix, never absolute), erroring with `FmqlError` when the path resolves outside the workspace root. Symlinks are followed on both sides so a symlinked-into-workspace absolute path normalizes correctly. `read_packet_ids_from_stdin(workspace_root, *, stream=sys.stdin, cwd=None)` reads one path per line, skipping blanks and `#` comments, deduping order-preservingly, defaulting `cwd` to `workspace_root` so pipelines round-trip regardless of process cwd. Internal `_normalize` helper takes a pre-resolved root so the loop resolves once per stream, not once per line. Module-level `STDIN_PATHS_MARKER = "-"` constant shared across CLI entry points.

- **`packages/fmql/src/fmql/cli/cmd_query.py`** — special-cases `query == "-"` (after workspace resolution, before `parse_cypher`) to dispatch into the new `_run_stdin_query` helper. Stdin path reads ids, builds a `Query.from_ids(ws, ids)` directly, then chains `--follow` / `--search` / `--limit` exactly as the regular query path does. `--format` defaults to `paths` in stdin mode (matches input shape). Replaced the leaky `Query(ws, _stages=(IdSetStage(...),))` constructor call at the existing `use_query_path` branch with `Query.from_ids` too.

- **`packages/fmql/src/fmql/cli/cmd_update.py`** — added optional second positional `stdin_marker: Optional[str]`. Anything other than `-` raises a clear `FmqlError`. When `-`, reads ids via `read_packet_ids_from_stdin` and passes them as `pre_filter_ids` to `compile_cypher_ast`. The Cypher (still required to contain `SET`/`REMOVE`) stays in the first positional; stdin only intersects the MATCH anchor.

- **`packages/fmql/src/fmql/cypher/executor.py`** — `compile_cypher_ast` and `_enumerate` gained a keyword-only `pre_filter_ids: Optional[frozenset[PacketId]] = None`. When set, `_enumerate` intersects the anchor candidate set (sorted by id, order-preserving) with the filter before edge expansion. Additive change; default is `None`, no existing caller affected.

- **`packages/fmql/src/fmql/cli/cmd_serialize.py`** — added `--workspace/-w` option. With `-w`, the positional path is normalized through `normalize_to_workspace`; out-of-workspace absolutes fail clean. Without `-w`, the legacy "open whatever path you got" behavior is preserved so existing scripts that pipe arbitrary absolute paths still work. New `_resolve_serialize_target` helper carries the carve-out logic.

- **`packages/fmql/src/fmql/query.py`** — new `Query.from_ids(workspace, ids)` classmethod wrapping the `IdSetStage` construction. Removes the `_stages=(IdSetStage(...),)` leaky-abstraction pattern at two CLI call sites and provides a proper public seam for tests and stdin handlers.

- **README** (`packages/fmql/README.md`) — new "Workspace-relative paths everywhere" subsection in the CLI reference describing the three-surface rule (positional, stdin, output) and the two stdin pipelines (`query → query`, `query → update`). Serialize row in the surface table updated to note `-w` is optional. Cross-link to ADR 0019.

- **ADR 0019 (`docs/decisions/0019-cli-stdin-dash-reads-packet-ids.md`)** — five decisions captured: (1) `-` reads packet ids, not Cypher text; (2) `fmql update '<CYPHER>' -` intersects on the anchor variable, SET stays explicit; (3) lenient blanks/`#`-comments on stdin; (4) stdin relative paths default to workspace-rooted (not cwd-rooted) for cwd-independent round-trips; (5) out-of-workspace fails loud, in-workspace-but-no-packet silently drops. Five alternatives explicitly rejected with rationale.

- **Tests (+37):**
  - `tests/cli/test_paths.py` (new, 14 tests) — `normalize_to_workspace`: abs-inside / abs-outside / relative-against-cwd / `..` inside ws / `..` escaping ws / POSIX form / no `./` prefix / empty / workspace root rejection / symlink resolution. `read_packet_ids_from_stdin`: blank+`#` skip / dedupe order / outside error / empty stream / absolute inside / workspace-root cwd default (with `monkeypatch.chdir` to verify cwd independence).
  - `tests/cli/test_query_stdin.py` (new, 9 tests) — emit-same-ids round-trip / cwd-independent round-trip (chdir twice) / absolute paths on stdin / blank+comment skip / empty stdin / outside-workspace error / silent drop of missing packets / `--format json` / `--limit` cap / chains with `--follow`.
  - `tests/cli/test_update_stdin.py` (new, 7 tests) — writes-only-listed-packets / intersect-with-WHERE / non-stdin invocation back-compat / outside-workspace error / non-dash second positional rejected / query→update pipeline / empty stdin no-op.
  - `tests/cli/test_serialize_cmd.py` (+4 tests) — `-w` normalizes absolute inside / `-w` rejects absolute outside / `-w` resolves relative against cwd / legacy back-compat (no `-w` + absolute opens directly).

- **Workflow housekeeping:** archived prior STATUS body (task 0007 outcome) to `docs/changelog/0017.md`; flipped task 0008 to `done` (2026-05-18); updated `docs/roadmap.md` Phase: workspace row.

## Notes

- **Stdin relative paths default to workspace-rooted, not cwd-rooted, by design.** The spec's round-trip example demands cwd-independence between piping commands. The source emits workspace-relative ids; the sink interprets the same frame. Pinned in ADR 0019 §4 and `read_packet_ids_from_stdin`'s docstring. Positional CLI args keep the conventional cwd-rooted interpretation since they're shell-typed.

- **Stdin filter intersects on the anchor variable only.** For `fmql update '<MATCH (a)-[:f]->(b) SET ...>' -`, the stdin ids constrain `a`; `b` enumerates from edge traversal as usual. Filtering every bound var's pid would refuse legitimate edge fan-out. Captured in ADR 0019 §"Consequences" and the rejected alternative.

- **`fmql serialize` keeps the no-`-w` carve-out** rather than always demanding a workspace. Serialize is a per-document utility (no Workspace scan), and existing scripts pipe arbitrary absolute paths into it. The carve-out is one branch in `_resolve_serialize_target`; the new rule kicks in only when the user explicitly opts in via `-w`.

- **`--out` / `--index` (index/search) backend locations stay opaque** — backends may accept URIs (`sqlite:///…`), not just paths. Normalizing them would be wrong. Documented in the audit table; no code change.

- **`compile_cypher_ast`'s new `pre_filter_ids` is additive and keyword-only.** Only `cmd_update.py` passes it today. Verified `fmql-semantic` doesn't call this function — change scope is internal to `fmql`.

- **Simplify pass landed three real cleanups before finalize:** (1) deduplicated `STDIN_PATHS_MARKER` across cmd_query and cmd_update into `_paths.py`; (2) added `Query.from_ids` public factory replacing `Query(ws, _stages=(IdSetStage(...),))` at two CLI call sites; (3) hoisted `workspace_root.resolve()` out of the stdin loop via a private `_normalize` helper. The `_resolve_lenient` seam function was inlined as one-liner.

- **Out of scope / deferred:**
  - Per-line strict mode for stdin (error on unknown ids rather than silent drop). The current intersect-with-workspace mirrors `IdSetStage`'s existing semantics; future `--strict-stdin` could opt in.
  - `fmql serialize`'s positional taking `-` for stdin markdown — that's already `fmql deserialize`'s job (read structured `{header, body}` from stdin). Adding a "read raw markdown from stdin" mode to serialize would duplicate.

## Verification

- `make format` — reformatted four new test files (line wrapping in long invoke calls); rerun clean.
- `make lint` — clean first pass (ruff + black --check).
- `make test` — `fmql` 854 passed (was 817 on `main`; +37 = 14 in `test_paths.py` + 9 in `test_query_stdin.py` + 7 in `test_update_stdin.py` + 4 in `test_serialize_cmd.py` + 3 from existing serialize tests now exercising the `_resolve_serialize_target` carve-out). `fmql-semantic` 56 passed.
