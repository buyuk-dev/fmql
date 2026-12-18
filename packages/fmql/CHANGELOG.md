# Changelog

## [0.4.0] - 2026-12-18

### Changed (BREAKING)

- `fmql subgraph` no longer takes `--diagnose`. It always prints resolver-mismatch warnings, since following links is the command's whole purpose. `query` and `update` keep `--diagnose`. See ADR 0018.
- In a query that sets fields and returns them, such as `SET t.status = "archived" RETURN t.status`, `RETURN` shows the values after the write, not the ones before it. A dry run shows the values the write would give.
- The path length `*..0` is refused, as `*0` already was.

### Added

- Wikilinks. In a body, `[[Note]]` and `[[Note|alias]]` become `mentions` edges. In frontmatter, a value or list item wholly inside `[[...]]` becomes an edge named after its field, without going through the field's resolver. A link finds its target by file name, or by its path from the workspace root with or without `.md`. A `#heading` or `^block` part links to the whole file. See ADR 0012.
- Embeds. In a body, `![[Note]]` becomes an `embeds` edge, kept apart from `mentions`. An embed of a file that is not markdown, such as `![[image.png]]`, does not resolve. See ADR 0013.
- Markdown inline links. In a body, `[text](path.md)` becomes a `mentions` edge alongside wikilinks. In frontmatter, a whole value `[label](path)` becomes an edge named after its field. The path is read from the linking file's folder, and a leading `/` reads it from the workspace root. Links to URLs, anchors alone and images are left out. See ADR 0014 and ADR 0015.
- Directory links. A link ending in `/`, such as `[docs](docs/)`, finds the folder's index file: the first of the names in `fmql.directory_link_indexes` in `WORKSPACE.md`, by default `WORKSPACE.md`, `index.md`, then `README.md`. See ADR 0016.
- `--diagnose` says why a markdown link did not resolve: `above_root`, `directory_no_index`, `missing_leading_slash` (with the `/path` that would resolve), `outside_workspace` or `unresolved`. See ADR 0017.
- Keys. `fmql.keys` in `WORKSPACE.md` maps a folder to a field, such as `spec: id`. A wikilink such as `[[42]]` in a document of that folder then finds the document there whose `id` is 42, and `[[spec/42]]` names the folder as well. The new `key` resolver does the same for a frontmatter field, such as `fmql.resolvers.depends_on: key`. Keys that read as the same whole number match, so `42`, `'42'` and `'0042'` name one document. A `keys` that is not a mapping of folders to field names, or that names one folder twice, is refused when the workspace loads.
- Packet ids from stdin. A `-` as the positional of `fmql query` reads packet ids, one per line, and `fmql update '<CYPHER>' -` limits the update to them. Each id is read as a path from the workspace root, and a path outside the workspace fails cleanly, so `fmql query --format paths | fmql query -` works from any folder. See ADR 0019.
- `fmql serialize` takes `-w <workspace>`, as the other commands do. A file outside the workspace is then an error.
- `--fast` on every command that reads or writes files, and `fast=True` in Python. Frontmatter is read and written with PyYAML on libyaml: several times quicker, with the same values, but a write keeps no comments, quoting or layout. Without it nothing changes. PyYAML (`pyyaml>=6.0`) is a new dependency.
- `--strict` on every command that reads files, and `strict=True` in Python. A value shaped like a number or date that is not a valid one is an error, and a workspace scan skips its file with a warning.
- A resolver-mismatch warning says how the field's values were seen, such as `observed as list[int] in 17 packet(s)`.
- `fmql --help` points to `fmql describe -w <workspace>` for the fields and value types a workspace holds.

### Fixed

- A value shaped like a number or date that is not a valid one, such as `2024-13-45`, no longer stops the workspace scan. It is read as the text written, with a warning naming the file and the value.
- Text search looks in each file's frontmatter as YAML. Before, it looked in a Python representation of it, and in empty text for every file after one it failed on.
- A quoted string in a Cypher query may hold a keyword or a function name, such as `WHERE n.title = "CALL me"`, `WITH`, `UNION` or `min(`. Such queries were refused.
- Error messages no longer name the removed `fmql cypher` or `:=`. `fmql update` with no `SET` or `REMOVE`, or with `RETURN` or `ORDER BY`, says to use `fmql query`. An `--option` value that starts with `[` or `{` is refused with a hint to quote it.

### Documentation

- The README, `docs/design.md`, `docs/plugins.md` and the examples README are corrected where they disagreed with the code. They now say that `*n` means one to `n` hops (Neo4j reads it as exactly `n`), which date forms Cypher accepts, and that a `WHERE` cannot compare a field with a fixed date.
- The entries for earlier releases in this changelog are corrected where they were wrong when written.
- The fmql agent skill (`packages/fmql/skills/fmql/`) covers semantic search in a reference file, in place of a separate fmql-semantic skill.

## [0.3.0] - 2026-05-04

### Removed (BREAKING)

- The qlang filter DSL is gone. The `fmql.qlang` module (`grammar.lark`, `compile.py`, `__init__.py`) is deleted. There is no shim, no fallback, no "did you mean" — see [docs/tasks/0021](../../docs/tasks/0021-deprecate-qlang-rename-cypher-to-query.md) for the rationale.
- `fmql cypher` is removed as a standalone command (folded into `fmql query`).
- The legacy ergonomic edit commands `fmql set`, `fmql append`, `fmql remove`, `fmql rename`, `fmql toggle` are deleted. Their function is subsumed by `fmql update '<Cypher SET/REMOVE>'`.
- Cypher function shortcuts `id()`, `uuid()`, `slug()`, `path()` are removed from the function registry. Compose `field(resolve(v, "<name>"), "<name>")` (or `resolve(v, "path")`) explicitly. Each removed name now raises with a hint at the explicit form. See ADR 0008.

### Changed (BREAKING)

- `fmql query` now speaks the Cypher subset that `fmql cypher` used to speak; it absorbed the old qlang command's name. The old qlang argument form (`'status = "active"'`) no longer parses — pass full Cypher (`'MATCH (t) WHERE t.status = "active" RETURN t'`).
- `fmql subgraph` seed argument is now a Cypher query (e.g. `'MATCH (t) WHERE t.uuid = "task-1" RETURN t'`) instead of a qlang predicate.
- `fmql index --filter` accepts a Cypher query instead of a qlang predicate.
- All CLI commands (`query`, `subgraph`, `describe`, `update`, `index`, `search`) now take a single `-w/--workspace` flag (default cwd) instead of mixed positional/`--target`/`--workspace` shapes. `-w <file>` and `-w <missing>` produce clean errors instead of Python tracebacks.
- The new `fmql query` keeps the old qlang command's traversal/search flags: `--follow`, `--depth`, `--direction`, `--include-origin`, `--search`, `--index`, `--index-location`. These chain a `Query` walk after the Cypher result and require `RETURN` to be a single packet variable.
- `--format` on `fmql query` now supports `paths` (default for single-packet-var `RETURN`), `rows` (default otherwise), and `json`.

### Added

- `fmql update '<Cypher>'` — bulk migrations driven by Cypher `SET`/`REMOVE` clauses (e.g. `MATCH (t) WHERE t.status = "todo" SET t.status = "active"`).
- Cypher `SET` clause with operators `=` (replace) and `+=` (list append). `+=` initializes absent fields as a list and appends; nested-list RHS appends the inner list as an element. See ADR 0008 for divergence from Neo4j's map-merge `+=`.
- Cypher `REMOVE` clause (`REMOVE t.field, t.field2`), with conflict detection against `SET` on the same field.
- Cypher binary `+` on value expressions for Neo4j-portable list/string/number concatenation. Type rules: list+list extends, list+scalar appends, scalar+list prepends, str+str, num+num; mixed types error per-packet without aborting the whole plan. `null` propagates. See ADR 0011.
- Cypher unary `NOT` in value expressions (subsumes the old `toggle` command: `SET t.flag = NOT t.flag`).
- Neo4j-style list comprehensions (`SET t.tags = [x IN t.tags WHERE x <> "foo"]`).
- Cypher backtick-quoted identifiers for hyphenated frontmatter keys (e.g. `` n.`org-type` ``). Resolves [#15](https://github.com/buyuk-dev/fmql/issues/15).
- Cypher `LIMIT N` clause and `--limit` flag on `fmql query`.
- Cypher `WHERE` extensions: `NOT IN`, `IS NOT NULL`, and the bare `null` literal.
- String and number literals as items in Cypher `RETURN` (e.g. `RETURN t, "active"`).
- Cypher pseudo-fields `_id` and `_path` on packets (`_id` is another name for `_path`, the document's path from the workspace root), available in `MATCH`/`WHERE`/`SET`/`RETURN`/`ORDER BY`. Virtual properties `t.path`, `t.filename`, `t.slug` likewise available.
- `fmql serialize` / `fmql deserialize` commands for round-tripping a frontmatter document through a structured `{header, body}` JSON or YAML form. YAML round-trip is byte-identical for canonical inputs; JSON preserves keys/ordering/body but loses YAML-specific metadata.
- `fmql.parse`, `fmql.parse_file`, `fmql.serialize` exposed at the top level of the `fmql` package.
- Cypher list literals in `SET` for assigning list values (e.g. `SET t.tags = ["a", "b"]`).
- `IdResolver` builtin (registered as `id`) — matches on the `id` frontmatter field with int/str cross-coercion. Fixes silent empty-edge results for the common numeric-id case (YAML coerces unquoted ints).
- `WORKSPACE.md` `fmql:` config block: per-field resolver bindings via `fmql.resolvers.<field>: <name>`, optional `fmql.default_resolver`, and `fmql.diagnose: true` to enable diagnostics workspace-wide.
- `--diagnose` flag on `query`, `subgraph` (default off): emits stderr warnings naming unresolved values, current resolver, and a suggested resolver. Resolver precedence on follow: explicit CLI `--resolver` > WORKSPACE.md per-field binding > default.

### Documentation

- New "Cypher subset — divergences from Neo4j" section in the README, plus "Portability tips" listing rewrites for queries that should also run on Neo4j.
- ADR 0008 (Cypher divergences from Neo4j: `+=` semantics, removed function shortcuts).
- ADR 0011 (binary `+` per-packet error routing).

### Unchanged

- The Python kwargs API (`Query(ws).where(status="active", priority__gt=2)`) is unaffected — it builds `Predicate` nodes directly without going through any grammar.

## [0.2.3] - 2026-04-21

### Fixed

- `fmql version` (and `fmql.__version__`) now report the installed package version instead of a hand-maintained literal that had drifted (0.2.2 shipped still reporting `0.2.1`). `__version__` is now derived from `importlib.metadata.version("fmql")` so the single source of truth is `pyproject.toml`.

## [0.2.2] - 2026-04-21

### Added

- `fmql subgraph WORKSPACE SEED_QUERY --follow FIELD [...]` command: returns the reachability closure around seed packets as `{nodes, edges}` JSON. Supports `--depth N|'*'` (default: full closure), `--direction {forward,reverse}`, `--resolver {path,uuid,slug}`, `--include-origin/--no-include-origin`, and `--ids-only`.
- `fmql subgraph --format {raw,cytoscape}` flag. `raw` (default) preserves the `{nodes, edges}` shape; `cytoscape` emits `{elements: {nodes, edges}}` with Cytoscape.js-compatible `data` wrappers and synthesized edge IDs (`source__field__target`), ready for `cy.add()` / `cytoscape({elements: …})`.
- Resolver-mismatch diagnostic: when traversal (on `query`, `cypher`, or `subgraph`) returns zero edges from seeds that do have reference fields, a hint is emitted to stderr pointing at likely resolver misconfiguration (e.g. UUID-style refs with the default `path` resolver).

## [0.2.1]

### Added

- `ORDER BY` clause in both the Filter DSL (QLang) and the Cypher subset. Supports multiple comma-separated keys with per-key `ASC`/`DESC` and optional `NULLS FIRST` / `NULLS LAST` (default follows SQL: `ASC` → nulls last, `DESC` → nulls first). Cypher ORDER BY keys may reference any bound variable, not just items in `RETURN`.
- `Query.order_by(field, *, desc=False, nulls="auto")` fluent method. Chained calls accumulate keys in declaration order.
- New `fmql.ordering` module exposing `OrderKey` and the shared sort-key helper.

### Changed

- `ORDER`, `BY`, `ASC`, `DESC`, `NULLS`, `FIRST`, `LAST` become reserved words (case-insensitive) in both the QLang and Cypher grammars. Existing queries using these as bare identifiers in keyword positions would have already been syntax errors; string/number/date literals are unaffected.
- Cypher's `ORDER BY` is now supported rather than rejected with `CypherUnsupported`.

## [0.2.0]

### Added

- Search-backend plugin architecture. Third-party packages can register backends via the `fmql.search_index` entry-point group and implement `ScanSearch` or `IndexedSearch` from `fmql.search`. See [docs/plugins.md](../../docs/plugins.md).
- `fmql index WORKSPACE --backend NAME [--out LOCATION] [--filter QUERY] [--field FIELD] [--force] [--option KEY=VALUE] [--format text|json]` builds an index for indexed backends.
- `fmql list-backends [--format text|json]` enumerates discovered backends.
- `fmql search QUERY --backend NAME [--workspace PATH] [--index LOCATION] [-k N] [--format paths|json|rows] [--option KEY=VALUE]`.
- `fmql query --index-location LOCATION` threads a location into `Query.search()` when `--index` names an indexed backend.
- Built-in `grep` backend (scan-based, no build step) — ships with core. Options: `regex=true`, `case_sensitive=true`.
- `fmql.search.conformance` — reusable assertions for third-party backends.

### Changed (breaking)

- Default search backend renamed from `text` to `grep`. `fmql query --search X` and `Query.search(X)` now default to `--index grep`. The previous `text` name is gone (no alias).
- `SearchIndex` Protocol removed from `fmql.types`. Use `ScanSearch` / `IndexedSearch` from `fmql.search`.
- `Workspace(..., search_indexes=...)` constructor kwarg removed. Backends are resolved through the entry-point registry, not per-workspace injection.
- `fmql.TextScanIndex` removed (replaced by `fmql.search.backends.grep.GrepBackend`).

### Removed

- Placeholder `fmql.contrib.semantic` and `fmql.contrib.sqlite` modules. Real backends now ship as separate packages (`fmql-semantic`, `fmql-fts`, …).

## [0.1.0]

Initial release.
