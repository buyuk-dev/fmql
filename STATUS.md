---
session_id: 7802b6b3-b59e-4dc9-a39d-171308586d9e
task_id: '0009'
branch: feature/fmql-semantic-apsw-backend
phase: done
started: '2026-05-18T20:41:05Z'
---
Task **0009 — fmql-semantic: switch from stdlib sqlite3 to apsw** finalized.

Branch: `feature/fmql-semantic-apsw-backend`. Plan: `~/.claude/plans/get-started-on-task-prancy-pnueli.md`. Spec: [`docs/tasks/0009-fmql-semantic-apsw-backend.md`](docs/tasks/0009-fmql-semantic-apsw-backend.md). ADR: [`docs/decisions/0020-sqlite-shim-lazy-begin-on-dml.md`](docs/decisions/0020-sqlite-shim-lazy-begin-on-dml.md).

## Outcome

- **New `packages/fmql-semantic/src/fmql_semantic/_sqlite.py`** — narrow stdlib-`sqlite3`-shaped surface (`connect`, `Connection`, `Cursor`, `Error`, `OperationalError`) over apsw. `Connection.execute` / `executemany` auto-issue `BEGIN` before the first INSERT/UPDATE/DELETE/REPLACE so tight DML loops coalesce into one transaction (the apsw default of per-statement autocommit would have meant one fsync per row under WAL — measured on a fresh-build indexing run). PRAGMAs and DDL fall through unchanged so `PRAGMA journal_mode=WAL` keeps working. `commit()` issues `COMMIT` iff `apsw.Connection.in_transaction` is true, making the call idempotent. `close()` commits before closing. `Cursor` proxies `fetchone` / `fetchall` / iteration over `apsw.Cursor` (apsw cursors are iterators, so the wrapper holds no extra state). `OperationalError = apsw.SQLError` is the alias matching the one `meta.read_all` catch site.

- **`packages/fmql-semantic/src/fmql_semantic/storage/connection.py`** — rewritten. `open_db(path, *, readonly=False, load_vec=True)` calls `_sqlite.connect(str(p), readonly=readonly)` directly instead of building a `file:...?mode=ro` URI. Extension-loading dance extracted into a private `_load_sqlite_vec(conn)` helper used by both `open_db` and `probe_extension_support`. The "Install Python via uv/pyenv/python.org" branch in the original `BackendUnavailableError` is gone — apsw makes it moot; only the sqlite-vec-not-installed branch remains. `probe_extension_support()` is now a sqlite-vec-only health check: apsw guarantees the loader, so the function returns False only when `import sqlite_vec` fails or the dylib won't load.

- **`packages/fmql-semantic/src/fmql_semantic/storage/writer.py` / `meta.py` / `dense.py` / `sparse.py`** — import + type-annotation swap from `sqlite3` to `_sqlite`. `meta.read_all`'s `except sqlite3.OperationalError` becomes `except _sqlite.OperationalError`. No behavior change — these files now route every connection call through the shim's stdlib-shaped surface. `backend.py` untouched (never imported sqlite3).

- **`packages/fmql-semantic/tests/test_extension_smoke.py` (new, +1 test)** — explicit smoke for the failure mode the migration exists to fix. Opens a fresh shim connection, calls `enable_load_extension(True)`, runs `sqlite_vec.load(conn)`, then `SELECT vec_version()`. Deliberately bypasses `open_db` so a regression in either layer (raw shim or storage policy) gets attributed correctly.

- **`packages/fmql-semantic/tests/{conftest.py, test_storage.py, test_conformance.py}`** — `sqlite3` imports swapped to `_sqlite`; raw `sqlite3.connect(location)` corruption calls in `test_storage.py` and `test_conformance.py` now go through the shim. Conftest skip message updated: no more "install via uv/pyenv/python.org" guidance since apsw makes that obsolete; only sqlite-vec-missing skips remain.

- **`packages/fmql-semantic/pyproject.toml`** — added `apsw>=3.42` (the version that ships Pythonic snake_case method aliases the shim relies on). Version bumped `0.1.2` → `0.1.3`.

- **`packages/fmql-semantic/README.md`** — deleted the "Python build must support loadable-extension `sqlite3`" caveat, the pipx-via-Homebrew workaround, and the entire "macOS + pyenv: extra setup required" section. Replaced with a one-paragraph note that the backend talks to SQLite through apsw's pre-built wheels — host Python's `sqlite3` build flags are irrelevant.

- **`packages/fmql-semantic/CHANGELOG.md`** — `[0.1.3] - 2026-05-18` entry under `### Changed` describing the apsw swap and `### Removed` noting the README caveat is gone. Index on-disk format unchanged; existing indexes remain readable.

- **ADR 0020 (`docs/decisions/0020-sqlite-shim-lazy-begin-on-dml.md`)** — captures the non-obvious choice the shim makes: lazy-BEGIN-on-DML to mirror stdlib's transaction semantics. Three alternatives rejected (per-statement autocommit, bracketed transactions at call sites via `with conn:`, SAVEPOINT-based context managers). The keyword-sniff scope (leading INSERT/UPDATE/DELETE/REPLACE) is explicitly bounded so future authors know when to widen.

- **Simplify pass landed five real cleanups before finalize:** (1) dropped the `getattr` fallback in `Connection.enable_load_extension` / `load_extension` — both name styles are available at apsw≥3.42, the `or` clause was unreachable; (2) dropped the bare `try/except Exception: pass` around `enable_load_extension(False)` — the disable can't fail right after the enable just succeeded; (3) trimmed the `_sqlite.py` module docstring's migration-narrative paragraph (the WHY about lazy-BEGIN stays, since it's load-bearing); (4) trimmed `probe_extension_support`'s docstring narrative; (5) extracted the duplicated `enable_load_extension → sqlite_vec.load → disable` dance from `open_db` and `probe_extension_support` into a private `_load_sqlite_vec(conn)` helper.

- **Workflow housekeeping:** archived prior STATUS body (task 0008 outcome) to `docs/changelog/0018.md`; flipped task 0009 to `done` (2026-05-18); updated `docs/roadmap.md` Phase: plugins/docs row.

## Notes

- **The lazy-BEGIN-on-DML choice is the one design decision visible to every call site.** apsw default would have correctness with catastrophic perf under WAL; bracketed transactions at the call site would have contradicted the "thin shim, call sites stay sqlite3-shaped" framing of the task. ADR 0020 §"Alternatives considered" walks the three rejected paths.

- **The shim is intentionally narrow.** Five module-level surfaces (`connect`, `Connection`, `Cursor`, `Error`, `OperationalError`) plus a handful of `Connection` / `Cursor` methods — exactly what `fmql-semantic` uses today. Adding surfaces is a deliberate act, not a reflexive one (ADR 0020 §"Decision" pins this).

- **`OperationalError = apsw.SQLError`** is a single-call-site alias (the `except` in `meta.read_all`). The narrower alias is more honest than aliasing `apsw.Error` (which would catch all SQLite errors); the failure mode that catch exists for — "no such table" on a brand-new database — is specifically an `SQLError`.

- **`open_db`'s `p.exists()` precheck for readonly mode** is kept rather than try-and-catch on `apsw.CantOpenError`. The `FileNotFoundError` raise is API surface (callers of `SemanticBackend.query` rely on it), and the cost is one syscall — same as the catch path.

- **`upsert_batch`'s per-row execute pattern in `writer.py`** is a pre-existing N+1 (3–5 statements per packet inside a loop, not in this diff). With apsw + lazy-BEGIN, these now batch into one transaction so the fsync cost is fine; statement-prepare overhead remains. A follow-up that switches to `executemany` for vectors/FTS inserts is left out of scope — it would change writer.py's shape and isn't load-bearing for the install-story fix.

- **Out of scope / deferred:**
  - Migrating `packages/fmql` (core) to apsw. Core doesn't use SQLite at all.
  - Removing the `sqlite-vec` dependency. It's still the vector store; apsw only replaces the Python adapter in front of SQLite.
  - Widening `_DML_KEYWORDS` to cover CTE-prefixed writes (`WITH ... INSERT ...`), `MERGE`, etc. fmql-semantic doesn't issue these; YAGNI until a call site needs it.

## Verification

- `make format` — 134 files unchanged on first pass.
- `make lint` — one ruff `I001` import-order miss in `storage/writer.py` (the `_sqlite` line landed before `__version__`); reordered, second pass clean.
- `make test` — `fmql` 854 passed (unchanged from main); `fmql-semantic` 57 passed (was 56; +1 from `test_extension_smoke.py`).
- Manual smoke via `uv run python`: apsw 3.53.1.0 installed, `PRAGMA journal_mode=WAL` persists (`('wal',)`), `vec_version` returns `v0.1.9`, CREATE doesn't auto-BEGIN, INSERT executemany does, commit ends the transaction, `OperationalError` (= `apsw.SQLError`) raises on missing table.
