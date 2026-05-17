---
session_id: 8a650c84-fecf-4b9e-aaaf-3f7ed5ba3833
task_id: '0034'
branch: feature/directory-link-resolution
phase: done
started: '2026-05-17T08:38:16Z'
---
Task **0034 — Directory link resolution** finalized.

Branch: `feature/directory-link-resolution`. Plan: `~/.claude/plans/get-started-on-task-compressed-meteor.md`. ADR: [`docs/decisions/0016-directory-links-resolve-via-index-list.md`](docs/decisions/0016-directory-links-resolve-via-index-list.md).

## Outcome

- **`packages/fmql/src/fmql/markdown_links.py`** — parser preserves trailing slashes (`_normalize_target` short-circuits the `.md` auto-append when `decoded.endswith("/")`). Resolver detects directory targets and probes the workspace's configured `directory_link_indexes` list after computing the resolved workspace-relative directory path. A single shared `_resolve_workspace_path(target, source_pid)` helper drives both file- and directory-mode path computation: leading-slash and empty targets anchor at the workspace root, bare targets go through source-relative join + `..` normalization. The directory branch passes `target[:-1]` so `[r](/)` (target `"/"`) routes correctly to the workspace-root case.

- **`packages/fmql/src/fmql/config.py`** — new `read_directory_link_indexes(cfg)` returns `tuple[str, ...]`. Default `("WORKSPACE.md", "index.md", "README.md")` exported as `DEFAULT_DIRECTORY_LINK_INDEXES`. Invalid configs (non-list, empty list, non-string item, empty-string item) raise `ConfigError` with a clear message naming the offending value.

- **`packages/fmql/src/fmql/errors.py`** — new `ConfigError(FmqlError)` class. The class was previously defined inside `fmql-semantic`; it's been promoted to the core so both packages share a single error type. Existing `pytest.raises(FmqlError)` patterns keep passing since `ConfigError` is a subclass.

- **`packages/fmql-semantic/src/fmql_semantic/errors.py`** — now a re-export shim (`from fmql.errors import ConfigError, FmqlError`). Existing `from fmql_semantic.errors import ConfigError` callsites in `dotenv.py`, `config.py`, and tests work unchanged.

- **`packages/fmql/src/fmql/workspace.py`** — new `directory_link_indexes: Iterable[str] | None = None` kwarg; stored as `tuple[str, ...]` on `self.directory_link_indexes`. Read order: kwarg → `WORKSPACE.md` config → default. Mirrors the existing `resolvers=` / `default_resolver=` shape.

- **ADR 0016 (`docs/decisions/0016-directory-links-resolve-via-index-list.md`)** — four decisions captured: (1) trailing slash is the directory signal at parse time, surviving into `MarkdownLinkTarget.target`; (2) shared path-computation helper, then index probe; (3) ordered workspace-wide list with `WORKSPACE.md` first by default; (4) `ConfigError` lifted to `fmql/errors.py`. Composition notes for tasks 0033 (pluggable strategies — index probe lifts into `SourceRelativeResolver` cleanly, no config-key change) and 0035 (kind-specific diagnostics — classification stays at the diagnostic layer). Seven alternatives considered with explicit rejection rationale.

- **README** (`packages/fmql/README.md`) — new `##### Directory links` subsection inside "Markdown inline links": examples (`[gtm](../gtm/)`, `[t](/docs/)`), config snippet, default order, composition with source-relative / leading-`/` / above-root, fallback semantics. WORKSPACE.md config snippet earlier in the README also lists `directory_link_indexes`.

- **Tests (+37 across 3 modules):**
  - `tests/test_markdown_links.py` (+14): parser pin (trailing-slash preserved without `.md` append), fragment+trailing-slash interaction, query+trailing-slash interaction, resolution covering default-order precedence (WORKSPACE.md wins over index.md), fallback to index.md when no WORKSPACE.md, fallback to README.md, source-relative `..` walk into target dir, leading-slash absolute, walks-above-root short-circuit, directory-with-no-index dangling, directory-absent dangling, `[r](/)` workspace-root resolution, programmatic `directory_link_indexes` override.
  - `tests/test_config.py` (+11): `read_directory_link_indexes` default + valid + four invalid-input branches, `ConfigError`-is-`FmqlError` pin, workspace default + config-from-file + kwarg-overrides-config + invalid-config-raises.
  - `tests/test_diagnostics_markdown_links.py` (+2): directory-link-with-no-index → unresolved diagnostic, directory-absent → unresolved diagnostic.

- **Workflow housekeeping:** archived prior STATUS body (task 0032 outcome) to `docs/changelog/0014.md`; flipped task 0034 to `done` with today's date (2026-05-17); added `0033`, `0034`, `0035` rows to `docs/roadmap.md` Phase: parser.

## Verification

- `make format` — reformatted `tests/test_diagnostics_markdown_links.py` (one assertion collapsed onto a single line) on first pass; rerun clean.
- `make lint` — clean first run (ruff + black --check).
- `make test` — `fmql` 800 passed (was 763 before, +37 from the new tests across three modules), `fmql-semantic` 56 passed.

## Notes

- **One unified path-resolution helper, not two.** A first cut had separate `_resolve_workspace_path` and `_resolve_directory_path` helpers — the second existed because a naïve `target.rstrip("/")` followed by the first helper produced wrong results for `target == "/"` (the source-relative branch swallowed it instead of routing to the workspace root). The /simplify pass collapsed them: the unified helper treats an empty `target` as workspace-rooted (alongside the existing leading-`/` case), and the directory branch passes `target[:-1]` (single-trailing-slash strip) before delegating. Same behavior, less surface.

- **`ConfigError` promotion is a one-line refactor in `fmql-semantic`.** The class was originally introduced in `fmql-semantic/errors.py` as a `FmqlError` subclass. Moving it to `fmql/errors.py` and re-exporting (rather than duplicating) means tasks 0033 and 0034 share a single error type, and the existing `from fmql_semantic.errors import ConfigError` call sites continue to work without code changes.

- **Trailing-slash-in-`target` carries the directory signal rather than a separate flag.** A flag-based approach (`MarkdownLinkTarget(raw, target, is_directory)`) would require dataclass-shape changes and would propagate through `match_whole_value_markdown_link` / equality tests. The string-signal approach keeps the dataclass stable; the convention is documented in the module docstring.

- **No CLI surface change.** All wiring lives in `Workspace.__init__` and `markdown_links.py`. Existing CLI commands (`query`, `subgraph`, `--diagnose`) pick up directory-link resolution automatically.

- **Composition with task 0033 is mechanical.** When the pluggable strategy lands, the index-probing block lifts into `SourceRelativeResolver.resolve` as a cohesive "after normalize, before lookup" stage. The config key (`directory_link_indexes`) and the attribute (`workspace.directory_link_indexes`) stay stable across the refactor — strategy classes still consult the same workspace attribute. `WorkspaceRootResolver` would honor the same list if/when it ships.

- **Out of scope per task and ADR 0016:** walking nested directories for `WORKSPACE.md` (e.g., `gtm/` → `gtm/sub/WORKSPACE.md` if `gtm/WORKSPACE.md` is absent — non-deterministic); treating `[label](dir)` (no trailing slash) as a directory reference (the trailing slash is the explicit signal); HTML-style directory autoindex; attachment directories; configurable per-field directory index lists.
