# Architecture

FMQL is a query engine and editor for directories of markdown files with YAML frontmatter. It treats each file as a node ("packet") and treats reference-shaped frontmatter values and body links as edges. It runs as one local process: a Python library and a CLI (`fmql`) built on it. It has no server, no database and no ports.

The repository is a uv workspace with two PyPI packages (see `stack.md` for versions and tools):

- `packages/fmql/`: the core package (`fmql`). It holds the library, the Cypher-subset engine, the search plugin API with the built-in `grep` backend, and the CLI.
- `packages/fmql-semantic/`: a plugin package (`fmql-semantic`). It adds the `semantic` search backend, which needs an embedding provider and a local SQLite file.

The core package is split into components below by job, not by package. Imports go one way, from the bottom of this list up: `docio` ← `workspace` ← `query` ← `cypher` ← `cli`. `search` sits beside `query`. There are three exceptions, all lazy imports inside functions:

- `query` → `cypher`, in `Query.cypher`.
- `query` → `search`, in `Query._execute`.
- `query` → `cli`, in `EditPlan.apply`, which calls `fmql.cli._run.confirm_prompt`.

On top of that, `workspace`'s `diagnostics.py` imports `typer`, and `diagnostics.py` and `describe.py` both use `query`'s `filters.type_name`.

The words the code uses:

- **packet**: one markdown file. Class `Packet`. Task 0024 plans to rename it to `Document`.
- **packet id** (`PacketId`, a `str`): the file's path relative to the workspace root, in POSIX form with no `./`.
- **workspace**: the scanned directory.
- **resolver**: turns a frontmatter value into a packet id.
- **backend**: a search plugin.

## Components

| Name | Folder / files | What it is for |
|---|---|---|
| `docio` | `packages/fmql/src/fmql/parser.py`, `packet.py`, `yaml_io.py`, `yaml_libyaml.py`, `document_io.py`, `serialization.py` | Reads one document into a `Packet` and writes it back. Unchanged files round-trip byte for byte. Has two YAML paths: round-trip (ruamel.yaml, keeps formatting) and fast (PyYAML/libyaml, plain values). Converts a document to and from the `{header, body}` JSON/YAML shape. |
| `workspace` | `packages/fmql/src/fmql/workspace.py`, `config.py`, `resolvers.py`, `wikilinks.py`, `markdown_links.py`, `edges.py`, `traversal.py`, `subgraph.py`, `subgraph_formats.py`, `diagnostics.py`, `describe.py` | Scans a directory into packets and reads the `fmql:` block of `WORKSPACE.md`. Resolves references (resolvers, wikilinks, markdown links, directory links) and enumerates edges forward and reverse. Walks them (`follow`, subgraphs), reports links that do not resolve, and summarises the fields in use (`describe`). |
| `query` | `packages/fmql/src/fmql/query.py`, `filters.py`, `ordering.py`, `aggregation.py`, `edits.py`, `dates.py` | The Python query API: an immutable `Query` builder with filter, follow, search, id-set and order stages, plus grouping and aggregation. Also edit plans (`EditPlan`), which diff, preview and atomically write frontmatter changes. |
| `cypher` | `packages/fmql/src/fmql/cypher/` (`grammar.lark`, `compile.py`, `ast.py`, `expr.py`, `executor.py`) | The query language: a Cypher subset (MATCH / WHERE / SET / REMOVE / RETURN / ORDER BY / LIMIT). Parsed with Lark (Earley), turned into a `CypherAST` and run against a `Workspace`, giving result rows and/or an `EditPlan`. |
| `search` | `packages/fmql/src/fmql/search/` (`protocol.py`, `types.py`, `errors.py`, `registry.py`, `conformance.py`, `backends/grep.py`) | The search plugin API: the `ScanSearch` / `IndexedSearch` protocols, discovery through the `fmql.search_index` entry-point group, the built-in `grep` scan backend, and conformance assertions that plugins run in their own tests. |
| `cli` | `packages/fmql/src/fmql/cli/` (`main.py`, `cmd_*.py`, `_run.py`, `_paths.py`, `_coerce.py`) | The `fmql` command (Typer). One module per command group, plus shared helpers: workspace resolution, `--fast`/`--strict` options, the confirm prompt, plan rendering, exit codes, stdin path lists, `--option` value coercion. |
| `semantic` | `packages/fmql-semantic/src/fmql_semantic/` (`backend.py`, `config.py`, `dotenv.py`, `embeddings.py`, `reranker.py`, `dense.py`, `sparse.py`, `fusion.py`, `textprep.py`, `progress.py`, `_sqlite.py`, `storage/`) | The `semantic` `IndexedSearch` backend: hybrid retrieval. It combines dense embeddings (via LiteLLM, stored with sqlite-vec) and sparse BM25 (SQLite FTS5), fuses them with RRF (k=60) and can rerank through LiteLLM. Builds are incremental, using content hashes. |
| `viewer` | `examples/viewer.html` | A standalone HTML page that loads cytoscape.js from a CDN and shows a graph file written by `fmql subgraph --format cytoscape`. It has no build and no tests. |

Two modules are shared by all core components:

- `packages/fmql/src/fmql/errors.py`: the exception tree.
- `packages/fmql/src/fmql/types.py`: `PacketId` and the `Resolver` protocol.

`packages/fmql/src/fmql/__init__.py` is the library's public surface (see "Interfaces").

Parts of the repository that are not components:

- **Agent skills**: `packages/fmql/skills/fmql/SKILL.md` and `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`. They describe the CLI to coding agents. They are not in the wheels, which hold only `src/<import_name>`, and nothing checks them against the code.
- **Design and process documents**: `docs/`.
- **Sample vault**: `examples/vault_1/`, a six-note vault used in docs and by hand.
- **Test fixture tree**: `packages/fmql/tests/fixtures/project_pm/`.

## Interfaces

### `fmql` library (public surface, `packages/fmql/src/fmql/__init__.py`)

`from fmql import ...` gives these names:

- **Core classes**: `Workspace`, `Query`, `Packet`.
- **Grouping and aggregation**: `GroupedQuery`, `Count`, `Sum`, `Avg`, `Min`, `Max`.
- **Cypher**: `compile_cypher`, `CypherResult`.
- **Describe**: `describe`, `FieldStat`, `WorkspaceStats`.
- **Edits**: `EditPlan`, `EditOp`, `ApplyReport`.
- **Errors**: `CypherError`, `CypherUnsupported`, `EditError`. `FmqlError`, the base class, is not exported at the top level; import it from `fmql.errors`.
- **Parsing**: `parse`, `parse_file`, and `serialize` (an alias of `parser.serialize_packet`).
- **Resolvers**: `RelativePathResolver`, `UuidResolver`, `SlugResolver`, `IdResolver`, `resolver_by_name`.
- **Dates**: `now`, `today`.
- `__version__`, read from package metadata.

`packages/fmql/tests/test_public_api.py` pins this list.

### `docio`

- `parse(text, *, abspath, pid=None, fast=False, strict=False) -> Packet`
- `parse_file(path, *, pid=None, fast=False, strict=False) -> Packet`. Reads UTF-8 with `newline=""`, so line endings survive.
- `serialize_packet(packet, *, frontmatter=None, body=None, force_frontmatter=None, fast=False) -> str`
- `Packet` (a dataclass). Its fields:
  - `id`, `abspath`.
  - `frontmatter`: a ruamel `CommentedMap`, or a plain `dict` when read with `fast`.
  - `body`, `raw_prefix` (a BOM or `""`), `fence_style`, `eol` (`"\n"` or `"\r\n"`), `newline_at_eof`, `has_frontmatter`.
  - Methods: `as_plain()` (plain Python values) and `serialize(fast=)`.
- `packet.same_value(a, b)`: YAML-type-strict equality. `True` is not `1`, `1` is not `1.0`, and datetimes must match in offset.
- `yaml_io`:
  - `load_round_trip`, `dump_round_trip`, `load_fast`, `dump_fast`, `plain`.
  - `InvalidScalar`, a `YAMLError`.
  - `InvalidScalarText`, a `str` subclass that keeps the original tag and style.
- `document_io`:
  - `SerializeFormat` (`json` | `yaml`).
  - `to_obj`, `to_json`, `to_yaml`.
  - `from_obj`, `from_json`, `from_yaml`.
  - `serialize_packet_to(packet, fmt=)` and `deserialize_to_markdown(text, fmt=, fast=, strict=)`.
- `serialization.json_default`: `date` and `datetime` become ISO strings, and `Path` becomes `str`. Every JSON output that holds frontmatter values uses it.

### `workspace`

- `Workspace(root, *, glob=("**/*.md",), resolvers=None, default_resolver=None, directory_link_indexes=None, fast=False, strict=False)`.
  - The constructor scans at once. It raises `FileNotFoundError` when `root` is not a directory.
  - A file that fails to parse is skipped, with a `warnings.warn("skipped <pid>: ...")`.
  - The glob also matches files in hidden folders: `.x/y.md` is scanned.
- `Workspace` attributes: `root`, `glob`, `packets` (a `dict[PacketId, Packet]`), `resolvers`, `default_resolver`, `diagnose_default`, `directory_link_indexes`, `fast`, `strict`.
- `Workspace` methods:
  - `rescan()`, `get(pid)`, `len()`, iteration (over packets) and `in`.
  - `index_by_field(field)`, `index_by_stem()` and `reverse_index(field, resolver)`. These three are lazy and cached; only `rescan()` clears the caches.
  - `body_wikilinks(pid)`, `body_embeds(pid)` and `body_markdown_links(pid)`, parsed during the scan.
- Resolvers (`resolvers.py`) implement `Resolver.resolve(raw, *, origin, workspace) -> PacketId | None`:
  - `path` (`RelativePathResolver`, the default): relative to the origin file's folder.
  - `uuid` (`UuidResolver`): looks up the `uuid` field.
  - `slug` (`SlugResolver`): looks up the `slug` field, then falls back to the file stem.
  - `id` (`IdResolver`): looks up the `id` field, matching int and str either way.
  - `resolver_by_name(name)` builds one by name, and `name_for(resolver)` gives the name back.
- `config.py`:
  - `load_workspace_config(root)` returns the `fmql:` mapping from `<root>/WORKSPACE.md`, or `{}`.
  - Also `build_resolvers_from_config`, `read_diagnose_flag` and `read_directory_link_indexes`.
- `edges.py`: `iter_forward_targets(ws, pid, field, resolver)`, `iter_reverse_sources(...)`, `resolve_item(...)` and `iter_body_targets_for_field(...)`.
- `traversal.follow(ws, origin_ids, *, field, depth=1, direction="forward", resolver=None, include_origin=False) -> list[PacketId]`. `depth` takes an int, `"*"` or `"all"`, and the result is sorted.
- `subgraph.collect_subgraph(ws, origins, *, fields, depth="*", direction="forward", resolver=None, include_origin=True) -> Subgraph(nodes, edges)`. An `Edge` has `source`, `target` and `field`.
- `subgraph_formats`: `SubgraphFormat` (`raw` | `cytoscape`) and `format_subgraph(payload, fmt)`.
- `wikilinks.py` / `markdown_links.py`: the parsers and resolvers for `[[X]]`, `![[X]]` and `[label](path)`, with the special field names `mentions` and `embeds`.
- `diagnostics.py`:
  - `diagnose_field`, `diagnose_wikilinks` and `diagnose_markdown_links`.
  - `emit_resolver_warnings` and `maybe_emit_warnings`, which write to stderr through `typer.echo`.
  - The markdown-link miss kinds are `ambiguous`, `unresolved`, `above_root`, `missing_leading_slash`, `outside_workspace` and `directory_no_index`.
- `describe.py`: `describe(ws, *, top_n=5) -> WorkspaceStats`, `format_text` and `format_json`.

### `query`

- `Query(workspace)`. Each method returns a new `Query`:
  - `where(**kwargs)`: keys are `field` or `field__op`. The ops are `eq`, `ne`, `not`, `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `contains`, `icontains`, `startswith`, `endswith`, `matches`, `exists`, `not_empty`, `is_null` and `type`. These kwargs read the frontmatter only: virtual fields (`path`, `_id`) exist in Cypher alone.
  - `where_expr(ExprNode)`, `follow(field, depth=, direction=, resolver=, include_origin=)` and `all()`.
  - `search(query, index="grep", location=None, options=None)`.
  - `cypher(text)`: needs a single-variable `RETURN`.
  - `order_by(field, desc=, nulls="auto"|"first"|"last")` and `order_by_keys`.
  - `Query.from_ids(ws, ids)`.
- Terminal operations:
  - `ids()` and iteration (yields `Packet`).
  - `group_by(field) -> GroupedQuery`, which offers `groups`, `count`, `sum`, `avg`, `min`, `max` and `aggregate(**aggs)`.
  - `set(**kv)`, `remove(*fields)`, `rename(**old_to_new)`, `append(**kv)` and `toggle(*fields)`. Each returns an `EditPlan`.
- `EditPlan(workspace, ops)`. Every method takes `fast=`:
  - `compile()`, which gives `FileChange`s (`before`, `after`, `error`).
  - `preview()`, `preview_diff()` (a unified diff of `a/<pid>` against `b/<pid>`), `preview_errors()` (lines of the form `!! <pid>: <msg>`), `dry_run()`, `summary()` (`"N changed, N skipped (error), N no-op"`) and `has_changes()`.
  - `apply(confirm=True, confirm_fn=None, preview_out=None)` returns an `ApplyReport` (`written`, `skipped`, `errors`, `aborted`).
- `dates.py`: `today()`, `now()` and `resolve_sentinel("today-7d")`. The units are `s`, `m`, `h`, `d` and `w`; the bases are `today`, `now`, `yesterday` and `tomorrow`.

### `cypher`

- `parse_cypher(text) -> CypherAST`.
- `compile_cypher(text, ws) -> CypherResult`. It requires `RETURN` and never writes.
- `compile_cypher_ast(ast, ws, *, pre_filter_ids=None) -> CypherExecution(plan, result)`. It never writes: writing is `plan.apply`.
- `CypherResult`:
  - `columns` and `rows`.
  - `is_scalar` and `scalar`, set when `RETURN count(x)` is the only item.
  - Column names: `a`, `a.field`, `count(a)`, or a literal's source text.
- The language: `packages/fmql/src/fmql/cypher/grammar.lark`, documented in `packages/fmql/README.md` ("Query syntax", "Cypher details") and in ADR `docs/decisions/0008-cypher-divergences-from-neo4j.md`. In outline:
  - MATCH takes a single path pattern of `(v[:Label])` nodes. Labels are parsed and then ignored. Relations take the form `-[:field]->` and allow `*`, `*n`, `*a..b` and `*..b`.
  - WHERE values are literals only: string, number, bool, `null`, ISO date, or a date sentinel with an offset (`today+0d`). `today()` does not parse.
  - SET supports `=` and `+=` (append). The value expressions are `+`, `NOT`, list literals, list comprehensions, `resolve(x[, "resolver"])` and `field(pid, "name")`.
  - Virtual fields: `path`, `filename` and `slug`, all shadowed by frontmatter of the same name.
  - Pseudo-fields: `_id` and `_path`. They always hold the packet id, and SET or REMOVE on them is rejected.
- `_check_unsupported` in `compile.py` rejects these features before parsing: `CREATE`, `MERGE`, `DELETE`, `DETACH`, `OPTIONAL MATCH`, `WITH`, `UNWIND`, `shortestPath`, `allShortestPaths`, `SKIP`, `UNION`, `CALL`, `sum`/`avg`/`min`/`max`/`collect(`, `<-[` and comma-joined patterns.
  - It matches regexes against the raw text, case-sensitively, so an upper-case keyword inside a string literal is rejected too: `WHERE n.title = "CALL me"` fails with `CALL is not supported`.

### `search` (plugin API)

- `from fmql.search import ...` gives these names:
  - Protocols: `ScanSearch`, `IndexedSearch`.
  - Types: `SearchHit(packet_id, score, snippet=None)`, `IndexStats(packets_indexed, packets_skipped, packets_removed, elapsed_seconds)`, `BackendInfo(name, version, kind, metadata={})`.
  - Errors: `BackendNotFoundError`, `BackendUnavailableError`, `IndexVersionError`, `BackendKindError`.
  - Registry functions: `discover_backends()`, `get_backend(name)`, `is_indexed(b)`, `is_scan(b)`, `clear_cache()`.
- `ScanSearch` requires:
  - the attribute `name`;
  - `query(text, workspace, *, k=10, options=None) -> list[SearchHit]`;
  - `info() -> BackendInfo`.
- `IndexedSearch` requires:
  - the attribute `name`;
  - `parse_location(location)`, which raises `ValueError`;
  - `default_location(workspace) -> str | None`;
  - `build(packets, location, *, options=None) -> IndexStats`;
  - `query(text, location, *, k=10, options=None)`;
  - `info(location=None)`, which must not raise on a missing index.
- The `grep` backend (`fmql.search.backends.grep:GrepBackend`):
  - It is case-insensitive substring search over the body, and then over the frontmatter dumped as YAML.
  - Its options are `regex` and `case_sensitive`; any other option raises `ValueError`.
  - Every score is `1.0`, and hits come in packet-id order.
- `fmql.search.conformance` holds:
  - `default_workspace_factory(tmp_path)`;
  - `assert_scan_query_roundtrip`, `assert_scan_respects_k`, `assert_scan_empty_query` and `assert_scan_info`;
  - `assert_indexed_build_then_query`, `assert_indexed_build_is_idempotent`, `assert_indexed_handles_deletion`, `assert_indexed_info_tolerates_missing` and `assert_indexed_version_mismatch_raises`. This last one imports `pytest` lazily; pytest is not a runtime dependency.

### `cli` (`fmql`, console script `fmql = "fmql.cli.main:app"`)

Every workspace command takes `--workspace/-w ROOT` (default: the current directory). All commands except `list-backends` and `version` take `--fast` and `--strict`.

| Command | Arguments and options |
|---|---|
| `query QUERY` | `QUERY` is Cypher, or `-` to read packet ids from stdin. Options: `--format/-f paths\|rows\|json`, `--follow FIELD`, `--depth N\|*\|all`, `--direction forward\|reverse`, `--include-origin`, `--search TEXT`, `--index BACKEND` (default `grep`), `--index-location LOC`, `--resolver path\|uuid\|slug\|id`, `--diagnose`, `--dry-run`, `--yes`, `--limit N`. Also runs SET/REMOVE when the query has them. |
| `update QUERY [-]` | `QUERY` must contain SET or REMOVE, with no RETURN or ORDER BY. A trailing `-` limits the first MATCH variable to packet ids read from stdin. Options: `--resolver`, `--diagnose`, `--dry-run`, `--yes`. |
| `subgraph QUERY` | `QUERY` is a Cypher query with a single-variable RETURN, which picks the seeds. Options: `--follow FIELD` (required, repeatable), `--depth` (default `*`), `--direction`, `--resolver`, `--include-origin/--no-include-origin` (default on), `--ids-only`, `--format raw\|cytoscape`. |
| `describe` | `--format/-f text\|json`, `--top N` |
| `search QUERY` | `--backend` (default `grep`), `--index LOC`, `-k N` (default 10), `--format/-f paths\|rows\|json`, `--option KEY=VALUE` (repeatable) |
| `index` | `--backend NAME` (required, indexed backends only), `--out LOC`, `--filter CYPHER`, `--field F` (repeatable), `--force`, `--option KEY=VALUE`, `--format/-f text\|json` |
| `list-backends` | `--format/-f text\|json` |
| `serialize PATH` | `--format/-f json\|yaml`. With `-w`, `PATH` is first made workspace-relative; without it, the file is opened as given. |
| `deserialize` | `--format/-f json\|yaml`. Reads stdin and writes markdown to stdout. |
| `version` | Prints the `fmql` version. |

The same option names mean different things on different commands. On `query`, `--index` is a backend name and `--index-location` is an index location. On `search`, `--backend` is the backend and `--index` is the location.

### `semantic`

- `fmql_semantic.SemanticBackend` (`name = "semantic"`), registered as `semantic = "fmql_semantic:SemanticBackend"`:
  - `parse_location`: a non-empty path.
  - `default_location(ws)`: returns `<ws.root>/.fmql/semantic.db`.
  - `build`, `query` and `info(location=None)`. `info` gives `kind="indexed"`, with metadata read from the index's `meta` table, or `{location, error}`.
- Options (`config.resolve_config(options, kind=)`). Each kind rejects keys it does not know:
  - **build**: `env`, `model`, `api_base`, `api_key`, `batch_size`, `concurrency`, `max_tokens`, `fields`, `force`.
  - **query**: `env`, `model`, `api_base`, `api_key`, `reranker_model`, `reranker_top_n`, `rerank_required`, `no_rerank`, `dense_only`, `sparse_only`, `fetch_k`.
- Scores in `SearchHit` depend on the mode:
  - hybrid: the RRF score;
  - dense-only: `-distance`;
  - sparse-only: `-bm25`;
  - reranked: the reranker's relevance score.
- `snippet` is always `None`.
- The package has no CLI of its own. It is used through `fmql index --backend semantic` and `fmql search --backend semantic`.

### `viewer`

Open `examples/viewer.html` in a browser, then pick or drop a `.cyjs`/`.json` file. It has controls for layout, hiding isolated nodes, and searching nodes.

## Contracts

### Documents and workspace

- **`docio` ↔ disk: a frontmatter document's text.**
  - **Shape.** The file is UTF-8. It may start with a BOM. Then comes `---` plus an EOL, the YAML, and `---` followed by an EOL or the end of the file. The rest is the body.
  - **No frontmatter.** A file without that opening is a packet with `has_frontmatter=False` and empty frontmatter.
  - **Parse errors.** Frontmatter that is not a YAML mapping raises `ParseError`.
  - **Line endings.** The EOL style is detected from the first line ending and kept.
  - **Round trip.** `serialize_packet` of an unmodified packet gives back the exact bytes. Edits keep comments, quoting, key order and flow style on untouched keys, unless written with `fast`.
- **`docio`: the round-trip and fast YAML paths give the same values.**
  - **Fallback.** The fast path uses libyaml when PyYAML has it. For text it does not support (tags, merge keys, duplicate keys) it falls back to the round-trip loader, then makes the values plain.
  - **Fast writes.** They keep no formatting. With `fast`, a plan whose values do not change leaves the file untouched.
  - **Invalid scalars.** A plain scalar shaped like a number or date that is not a valid one (`2024-13-45`) is read as its text (`InvalidScalarText`), with a warning. With `strict` it is a `ParseError`, and a scan skips the file.
- **`docio` ↔ users and pipes: the `{header, body}` document (`fmql serialize` / `fmql deserialize`).**
  - The object is `{"header": {...}, "body": "..."}`. `header` is left out when the source had no fence pair, and is `{}` when the fence pair was empty.
  - No other keys are allowed.
  - JSON output uses indent 2 with `ensure_ascii=False`. YAML output writes a multi-line body as a literal block.
- **`workspace` → `docio`: `parse_file(path, pid=<workspace-relative POSIX path>, fast, strict)`.**
  - A `ParseError` or `OSError` skips the file, with a warning.
  - Packet ids are always relative to `Workspace.root` after `resolve()`.
- **`workspace` ← user: the `fmql:` block in `<root>/WORKSPACE.md` frontmatter.**
  - **Keys:**
    - `default_resolver`: a resolver name.
    - `resolvers`: a map from field to resolver name.
    - `diagnose`: a bool, otherwise `FmqlError`.
    - `directory_link_indexes`: a non-empty list of non-empty strings, otherwise `ConfigError`. The default is `[WORKSPACE.md, index.md, README.md]`.
  - **Errors.** An unknown resolver name raises `FmqlError` when the workspace loads.
  - **`WORKSPACE.md` is also a packet.** If it matches the glob, it is scanned like any other file.
- **`workspace` → resolvers: `Resolver.resolve(raw, *, origin, workspace) -> PacketId | None`.**
  - **Returns** `None` when nothing resolves; a resolver never raises for an unresolved value.
  - **Which resolver applies.** The first of these that is set:
    1. An explicit `resolver=` argument (`Query.follow`, `traversal.follow`, `collect_subgraph`).
    2. `workspace.resolvers[field]`: the `Workspace(resolvers=)` kwarg, falling back to `WORKSPACE.md`'s `resolvers`.
    3. `workspace.default_resolver`: the `Workspace(default_resolver=)` kwarg, then `WORKSPACE.md`'s `default_resolver`, then `path`.
  - **What `--resolver` sets on each command:**
    - `query` and `update`: the Workspace's `default_resolver`, plus an explicit resolver for `--follow` on `query`.
    - `subgraph`: the explicit resolver.
  - **Consequence (checked by running it).** In a Cypher MATCH relation, a field's resolver from `WORKSPACE.md` wins over `--resolver`. With `--follow`, `--resolver` wins.
- **`traversal` / `subgraph` / `cypher` / `diagnostics` → `edges`: edge enumeration.** `edges.py` is the only place edges are defined.
  - **Special fields.** `mentions` combines body `[[X]]` wikilinks with body `[label](path)` markdown links; the two syntaxes count as one edge type (ADR 0014). `embeds` is body `![[X]]` alone (ADR 0013).
  - **Frontmatter values.** Each item of a value, or of a list, is resolved by the first rule that matches:
    1. The whole value is `[[X]]`.
    2. The whole value is `[label](path)`.
    3. The field's resolver.
  - **Wikilinks.** Path-form targets (with `/`) are looked up as workspace paths, with `.md` appended if needed. Basename-form targets go through the stem index, and ties are broken by sorting the paths.
  - **Markdown links:**
    - Paths are relative to the source file; a leading `/` makes them relative to the workspace root (ADR 0015).
    - `.md` is appended only when the last segment has no extension.
    - External URLs, anchor-only links and images are dropped.
    - A trailing `/` resolves through `directory_link_indexes` (ADR 0016).
  - **Duplicates.** Targets are deduplicated per call. Reverse edges come from `Workspace.reverse_index(field, resolver)`.

### Query, Cypher and edits

- **`cypher` → `query`: WHERE compiles to `query`'s `ExprNode` tree.**
  - The tree is made of `PredNode`, `AndNode`, `OrNode` and `NotNode`, with `Predicate(field="var.field", op, value)`.
  - It is evaluated with `filters._OPS`, so Cypher comparisons have the same semantics as `Query.where`:
    - **Type-strict.** Values of different YAML types never compare (`bool` against `int`, `date` against `datetime`).
    - **Missing fields** match no comparison operator. `exists` and `is_null` have their own rules.
  - Cypher reads values through `cypher.expr.packet_field`: pseudo-fields first, then frontmatter, then virtual fields.
- **`cypher` → `edits`: SET/REMOVE become one `EditPlan`.**
  - **Op order per packet:** `remove`, then `set` (one op holding all assignments), then one `append` op per `+=`.
  - **Conflicts.** Two different values for the same field, or SET and REMOVE on the same field, raise `CypherError` before anything is written.
  - **Type errors.** A `+` type error (`BinaryOpError`) becomes a single `error` op for that packet, so the packet is skipped whole.
- **`query` / `cypher` / `cli` → `edits`: applying an `EditPlan`.**
  - **Per file, all or nothing.** The first op error leaves the file unchanged, and it is reported as `!! <pid>: <msg>`.
  - **Writes.** Each changed file is written to `<file>.tmp` and then `os.replace`d. It is then re-parsed into `workspace.packets` with the workspace's `fast`/`strict`.
  - **Confirmation.** `apply(confirm=True)` with no `confirm_fn` calls `fmql.cli._run.confirm_prompt`, which reads `/dev/tty`. A library caller must pass `confirm=False` or its own `confirm_fn`.
- **`cli` → `cypher`: `parse_cypher(text)`, then `compile_cypher_ast(ast, ws, pre_filter_ids=...)`, giving `CypherExecution(plan, result)`.**
  - **Rows.**
    - A bare variable gives the packet id.
    - `var.field` gives the plain value.
    - Rows are deduplicated, and sorted unless there is an ORDER BY.
  - **Limits.** `--limit` folds into the query's `LIMIT` (the smaller one wins), except on the `--follow`/`--search` path, where it slices the packets.
  - **`--follow` / `--search` need a single-variable RETURN, and no SET/REMOVE.** The CLI then runs `Query.from_ids(ws, ids)` with `.search()` and/or `.follow()`.
- **`query` → `search`: `Query.search()` as a filter stage.**
  - It calls `get_backend(index)` with `k = len(workspace)`.
  - An indexed backend gets `location` or `default_location(ws)`. If neither is set, it raises `BackendKindError`.
  - Hits only narrow the id set: results stay in packet-id order, and scores and ranking are dropped.

### CLI output

- **`cli` → users and pipes: output formats.**
  - **`paths`.** One workspace-relative packet id per line. This is the default for a single-variable RETURN, and the format that `query -` and `update … -` read back.
  - **`rows`.**
    - One tab-separated line per row: `null` is empty, bools are `true`/`false`, dates are ISO.
    - A `count(x)` query prints the bare number.
    - On `search`, a row is `<id>\t<score with 6 decimals>\t<snippet>`.
  - **`json`.** NDJSON, one object per line:
    - `{"id", "frontmatter"}` for a single-variable RETURN;
    - `{"columns", "row"}` otherwise;
    - `{"count": n}` for `count(x)`;
    - `{"id", "score", "snippet"}` on `search`.
  - **`subgraph`.** One JSON document:
    - `raw` is `{"nodes": [{"id", "frontmatter"?}], "edges": [{"source", "target", "field"}]}`; with `--ids-only`, nodes have no frontmatter.
    - `cytoscape` is `{"elements": {"nodes": [{"data": node}], "edges": [{"data": {source, target, field, id: "<source>__<field>__<target>"}}]}}`.
  - **`describe`.** Text, or JSON from `describe.format_json`.
  - **`index`.**
    - Text is five lines: `indexed N packet(s)`, `skipped …`, `removed …`, `elapsed …s`, `location …`.
    - JSON is the `IndexStats` fields plus `location`.
  - **`list-backends`.** Text is `name\tkind\tversion\tmodule:Class` per backend. JSON is a list of `{name, class, loaded, kind, version}`, or `{…, loaded: false, error}`.
- **`cli` ← stdin: packet ids, one per line (`query -`, `update '<cypher>' -`), ADR 0019.**
  - Blank lines and `#` lines are skipped.
  - Relative paths are read from the workspace root, not the current directory.
  - A path outside the workspace is an error (exit 2). A path inside it that names no packet is dropped silently.
  - Ids are deduplicated, keeping their order.
- **`cli` → users: errors and exit codes.**
  - **Exit 0.** Success, or a dry run that rendered.
  - **Exit 1.** Every file in an edit plan errored, so nothing was written.
  - **Exit 2.** One of:
    - an `FmqlError`, printed as `error: <message>` on stderr;
    - a user abort at the confirm prompt (`aborted.`);
    - a Typer usage error.
  - **Where it is handled.** `query` and `update` handle it through the `cli_guard` decorator. `subgraph`, `serialize`, `deserialize` and `describe` use their own `try`/`except`. `index` and `search` use `_handle_cli_error`, which re-raises with a full traceback when `FMQL_DEBUG` is set; no other command reads `FMQL_DEBUG`.
  - **What goes to stderr.** Edit previews (the diff) go to stdout, and the summary line goes to stderr. With `--dry-run`, the diff goes to stdout.

### Search plugins

- **`search` → plugin packages: the `fmql.search_index` entry-point group.**
  - **Discovery.** `discover_backends()` loads every entry point once and caches the result. A plugin whose import fails is skipped, with one line on stderr: `fmql: failed to load search backend '<name>' from '<value>': <error>`.
  - **Instantiation.** `get_backend(name)` instantiates the class with no arguments. An unknown name raises `BackendNotFoundError` listing the backends that are available.
  - **Kind.** It is decided by attributes, not by `isinstance`: a backend is "indexed" if it has both `build` and `parse_location`.
- **`cli` → indexed backend: `fmql index`, in this call order.**
  1. `get_backend(name)`. A scan backend is rejected with `BackendKindError`.
  2. Options are parsed from `--option KEY=VALUE`. Values go through `cli._coerce.coerce_value`:
     - quoted text becomes a string;
     - `true`/`false` become bools, and `null`/`none` becomes `None`;
     - integers, floats and `YYYY-MM-DD` dates become those types;
     - a value starting with `[` or `{` is an error.
  3. `--field` becomes `options["fields"]` (a list), and `--force` becomes `options["force"]=True`.
  4. A `Workspace` is built. The packets are those from `Query(ws).cypher(--filter).ids()`, or all of them, sorted by id.
  5. `location = --out or default_location(ws)`. If both are missing: `BackendKindError`.
  6. `parse_location(location)`.
  7. `build(packets, location, options=)` gives `IndexStats`.

  A `ValueError` from the backend becomes `error: …` and exit 2.
- **`cli` → backend: `fmql search`.**
  - **Indexed backends.** The location is `--index`, or `default_location(Workspace(-w))` when only `-w` is given; otherwise `BackendKindError`. The call is `query(text, location, k=, options=)`.
  - **Scan backends.** The call is `query(text, Workspace(-w), k=, options=)`.
- **`cli` → backend: `fmql list-backends`.** It instantiates each backend, then calls `info()` (scan) or `info(None)` (indexed).
- **`search.conformance` → plugin test suites: the `assert_*` helpers.**
  - They take a backend instance, a workspace factory (`{relpath: text} -> Workspace`) and, for indexed backends, a location.
  - `assert_indexed_version_mismatch_raises` also takes a `corrupt(location)` callable, and expects `IndexVersionError` from `query`.
  - `packages/fmql-semantic/tests/test_conformance.py` and `packages/fmql/tests/search/test_grep_conformance.py` use them.

### `semantic`

- **`semantic` → `fmql` (core): what the plugin imports.** The declared dependency is `fmql>=0.3.0`, and during development it resolves to the workspace copy. The plugin uses:
  - `fmql.__version__`;
  - `fmql.packet.Packet` (`id`, `body`, `as_plain()`);
  - `fmql.workspace.Workspace` (`root`);
  - `fmql.search.types` (`SearchHit`, `IndexStats`, `BackendInfo`);
  - `fmql.search.errors` (`BackendUnavailableError`, `IndexVersionError`);
  - `fmql.errors` (`ConfigError`, `FmqlError`), re-exported from `fmql_semantic/errors.py`.

  Because its errors subclass `FmqlError`, the core CLI prints them as `error: …` with exit 2.
- **`semantic` ← user: configuration.**
  - **Precedence, lowest to highest:**
    1. defaults;
    2. the process environment (`FMQL_EMBEDDING_*`, `FMQL_RERANKER_*`);
    3. a dotenv file named by `--option env=PATH`, read by the package's own parser;
    4. the other `--option` keys.
  - **Dotenv keys** are also copied into `os.environ` with `setdefault`, which is how provider credentials in a dotenv file reach LiteLLM.
  - **Required settings.** `build` needs an embedding model. `query` needs one unless `sparse_only` is set. `dense_only` and `sparse_only` cannot both be set.
- **`semantic` ↔ disk: the index file (SQLite, by default `<workspace>/.fmql/semantic.db`).**
  - **Opening.**
    - The file is opened through `fmql_semantic/_sqlite.py`, a sqlite3-shaped shim over apsw. It issues `BEGIN` before the first DML statement, and `commit()` ends the transaction (ADR 0020).
    - Writable connections set `PRAGMA journal_mode=WAL` and `synchronous=NORMAL`.
    - The sqlite-vec extension is loaded unless the query is sparse-only.
  - **Tables** (`storage/schema.py`). `packets.id` is the shared rowid of `vectors` and `packets_fts`.
    - `meta(key, value)`.
    - `packets(id, packet_id UNIQUE, content_hash, indexed_at)`.
    - `vectors`: `vec0`, `embedding float[dim]`.
    - `packets_fts`: `fts5`, `content`, tokenizer `unicode61 remove_diacritics 2`.
  - **`meta` keys:**
    - `format_version`, which is `1`;
    - `backend_version`, `fmql_version`, `embedding_model` and `embedding_dim`;
    - `fields`, joined with commas;
    - `built_at`, as UTC ISO.
  - **Version and model checks.**
    - A different `format_version` raises `IndexVersionError`.
    - A different `embedding_model` raises `BackendUnavailableError`.
    - `force` drops all tables first.
  - **Indexed text** (`textprep.py`).
    - The text is the first non-empty field among `fields` (default `title`, `summary`, `name`), then a blank line, then the stripped body.
    - It is cut at `max_tokens × 4` characters, with one warning per build.
    - The content hash is the SHA-256 of `"|".join(fields) + "\n" + text`. Unchanged hashes are skipped, and packets that are gone are deleted.
- **`semantic` → LiteLLM: embedding and rerank calls.**
  - **Embedding.** The call is `litellm.aembedding(model=, input=[texts], api_base?, api_key?)`. The response's `data[i]["embedding"]` is read.
    - Every `build` first makes one probe call, to learn the vector dimension.
    - It then embeds in batches of `batch_size`, with at most `concurrency` calls at a time, committing after each batch.
  - **Rerank.** The call is `litellm.arerank(model=, query=, documents=, top_n=, api_base?, api_key?)`, and `results[*].index` and `relevance_score` (or `score`) are read. It reuses the embedding `api_base`/`api_key`.
  - **Failures.**
    - An embedding failure raises `BackendUnavailableError`.
    - A rerank failure falls back to RRF order, with a `logging` warning, unless `rerank_required` is set.
- **`cli` → `viewer`: a `fmql subgraph --format cytoscape` file.**
  - The viewer reads `json.elements` (or the top-level object), labels nodes by `data.id` and labels edges by `data.field`.
  - The `raw` format does not fit `cy.add`.

## Environment

- **Runtime.**
  - Python ≥ 3.11 (`requires-python` in both packages). `.python-version` and CI use 3.11.
  - uv manages the environment: `uv sync` at the root installs both packages editable into `.venv/`.
  - The details are in `stack.md`.
- **Services.** None. There is no database server, queue or cache. The only network use is `semantic`'s calls to an embedding/rerank provider through LiteLLM; which provider depends on the model string, and it can be remote or local. The semantic tests replace these calls with fakes (`packages/fmql-semantic/tests/fakes/`), so the tests need no network.
- **Ports.** None.
- **Environment variables** (names only):
  - Core: `FMQL_DEBUG`, read only by `fmql index` and `fmql search`, where it shows tracebacks.
  - `fmql-semantic`: `FMQL_EMBEDDING_MODEL`, `FMQL_EMBEDDING_API_BASE`, `FMQL_EMBEDDING_API_KEY`, `FMQL_EMBEDDING_BATCH_SIZE`, `FMQL_EMBEDDING_CONCURRENCY`, `FMQL_EMBEDDING_MAX_TOKENS`, `FMQL_RERANKER_MODEL`, `FMQL_RERANKER_TOP_N`.
  - Provider credentials (such as `OPENAI_API_KEY`) are read by LiteLLM itself; their names depend on the provider.
- **Files read and written.**
  - **Reads:**
    - every `*.md` under the workspace root, hidden folders included;
    - `<root>/WORKSPACE.md` for configuration;
    - a dotenv file, when `--option env=` is given.
  - **Writes:**
    - edited `.md` files, through a sibling `<file>.tmp`;
    - `<workspace>/.fmql/semantic.db`, plus its `-wal`/`-shm` files.
  - Nothing else is written. There are no log files.
- **Terminal.** Edit confirmations read from `/dev/tty`. Without a terminal, the prompt fails and the command exits 2 with `use --yes`, so scripts pass `--yes` or `--dry-run`.
- **System packages.** None are required:
  - apsw's wheels bundle SQLite.
  - sqlite-vec's wheel ships the loadable extension.
  - PyYAML's libyaml binding is optional: without it, the fast path falls back to ruamel.
- **`fmql-semantic` tests.** If sqlite-vec cannot be imported or loaded, `packages/fmql-semantic/tests/conftest.py` skips that whole suite.
- **Operating systems.** CI runs on `ubuntu-latest`, and local development is on macOS. Nothing runs on Windows, and the `/dev/tty` prompt is POSIX-only.
- **Name clash.** This repository's root `WORKSPACE.md` (Wanda IDE settings) has the same name as fmql's configuration file. Running fmql with `-w .` on this repository reads it: it has no `fmql:` key, so the defaults apply, and it is also scanned as a packet.

## Conventions

### Written rules

- **`CLAUDE.md`:**
  - Develop on feature branches named `feature/<feature-name>`.
  - After implementing, run `make format`, `make lint` and `make test`.
  - "Write clean, modular and simple code."
- **`docs/monorepo.md`:**
  - Each package has its own version, `CHANGELOG.md` and README. The README is shipped to PyPI.
  - Releases are tagged `core-v<version>` / `semantic-v<version>`, never with an unprefixed tag. The publish workflows check the tag against the package's `pyproject.toml` version.
  - CI tests every package on every pull request.
  - Issues are labelled `package:core` / `package:semantic`.
- **Changelogs.** Per package, in Keep a Changelog style: `## [x.y.z] - YYYY-MM-DD`, then `### Added` / `### Changed` / `### Removed` (with BREAKING marked).
- **`docs/plugins.md`.**
  - Backends that write into a workspace should write to `<workspace>/.fmql/<backend-name>.*`.
  - Credentials come only from environment variables.
  - Plugin import failures must not crash the CLI.

### Process documents

This process is shown by the files and the git history; no single document states all of it.

- **Task specs** live in `docs/tasks/NNNN-<slug>.md`.
  - Frontmatter: `id`, `title`, `status` (`todo` | `open` | `done`), `priority`, `created`, `updated`, `tags`, `depends_on`, `phase`.
  - Sections: `## Goal`, `## Acceptance criteria`, `## Notes`.
  - Two files share the number 0038.
- **Decisions (ADRs)** live in `docs/decisions/NNNN-<slug>.md`.
  - Frontmatter: `id`, `title`, `status: accepted`, `created`, `updated`, `related`.
  - Sections: `## Context`, `## Decision`, `## Consequences`, `## Alternatives considered`.
  - Code comments and docstrings cite ADRs by number.
- **Task reports.** `STATUS.md` at the root holds the report on the current or last task.
  - Frontmatter: `session_id`, `task_id`, `branch`, `phase`, `started`.
  - When a new task begins, the previous body is archived to `docs/changelog/NNNN.md`. That file is numbered by archive order, not by task id: `0018.md` holds task 0008.
- **Roadmap.** `docs/roadmap.md` is regenerated from `docs/tasks/` with an fmql query, given in that file.
- **Ideas not yet specced** go in `TODO.md`.
- **Wanda IDE's task folder** `spec/` (the default; `WORKSPACE.md` sets no `task_dir`) exists and is empty. It is separate from the project's own `docs/tasks/`.
- **Commit messages.** One imperative summary line ("Add …", "Fix …", "Spec 0034 — …", "Task 0009 — …"), with no conventional-commit prefixes. Feature branches are merged into `main`.

### Layout and naming

- **Layout.**
  - Each package uses a `src/` layout: `packages/<pkg>/src/<import_name>/`, with tests in `packages/<pkg>/tests/`.
  - There is one module per concern, at the top level of `fmql/`. Subpackages exist only for `cypher/`, `search/` and `cli/`.
- **CLI commands.**
  - Each command group lives in `cli/cmd_<name>.py` as a function `<name>_cmd`. Typer options are declared as parameter defaults.
  - Commands are registered in `cli/main.py` with `app.command(name=...)(fn)`.
  - Shared CLI helpers are private modules: `cli/_run.py`, `cli/_paths.py`, `cli/_coerce.py`.
- **Module style.**
  - Almost every module begins with `from __future__ import annotations`. The exceptions are `__init__.py`, `errors.py` and `types.py`.
  - The code is fully type-hinted, but no type checker runs.
- **Value types.** These are frozen dataclasses: AST nodes, query stages, `Predicate`, `OrderKey`, `SearchHit` and the like. CLI choice types are `str, Enum` (`QueryFormat`, `SubgraphFormat`, `SerializeFormat`).
- **Extension points.**
  - Plugin points are `typing.Protocol` with `@runtime_checkable`: `Resolver`, `ScanSearch`, `IndexedSearch`.
  - Name-to-implementation tables are module-level dicts:
    - `resolvers._BY_NAME`;
    - `cypher.expr.REGISTRY` (functions);
    - `filters._OPS` (operators);
    - `subgraph_formats.FORMATTERS`;
    - `edges._BODY_TARGET_ITERATORS_BY_FIELD`.
- **Determinism.** Results are sorted by packet id unless an order is asked for.
- **Immutability.** `Query` is immutable; every builder method returns a new one.
- **Import cycles.** These are broken with imports inside functions (see the top of this file).
- **Private names.** A leading underscore marks module-private names. Some are still imported across modules, for example `filters._OPS`, `filters._comparable` and `packet._to_plain`.

### Errors and logging

- **Exception tree.** Every library error subclasses `fmql.errors.FmqlError`:
  - `ConfigError`;
  - `ParseError`;
  - `QueryError`, with subclasses `FilterError` and `CypherError`. `CypherError` in turn has `CypherUnsupported`, and `BinaryOpError` in `cypher/expr.py`;
  - `EditError`;
  - the four search errors in `search/errors.py`.
- **Other exceptions.**
  - YAML problems are raised as `ParseError`.
  - `Workspace` raises `FileNotFoundError` for a missing root.
  - Backends raise `ValueError` for bad locations or options.
- **Error text.** Messages are one line and mostly lower-case, and say what was wrong. Many name the fix: `use --yes`, `Rebuild with … --force`, `pass --out explicitly`.
- **CLI.** Every command catches `FmqlError`, prints `error: <message>` on stderr and exits 2. Tracebacks appear only for errors that are not `FmqlError`, or with `FMQL_DEBUG` on `index`/`search`.
- **Logging.** There is no logging setup.
  - The library uses `warnings.warn` for skipped files and for invalid scalars read as text.
  - Link diagnostics go to stderr through `typer.echo(err=True)`, only with `--diagnose` or `fmql.diagnose: true`. `subgraph` always emits them (ADR 0018).
  - Plugin load failures go to stderr through `print`.
  - `fmql-semantic` uses `warnings.warn` for truncation, and `logging.getLogger("fmql_semantic.reranker")` for the rerank fallback.

### Tests

- **Framework and files.**
  - Tests use pytest. Each package's `pyproject.toml` sets `testpaths = ["tests"]` and `-q`.
  - Test files are named `test_<module-or-feature>.py`, for example `test_cypher_set.py`, `test_traversal_wikilinks.py`, `test_diagnostics_markdown_links.py`.
  - Tests are plain `def test_<behaviour>()` functions; there are no test classes.
- **Folders.**
  - `packages/fmql/tests/`: library tests.
  - `packages/fmql/tests/cli/`: CLI tests, named `test_<command>_cmd.py` or `test_<cli feature>.py`. They drive `fmql.cli.main.app` through `typer.testing.CliRunner`.
  - `packages/fmql/tests/search/`: the registry, grep and conformance tests.
  - `packages/fmql-semantic/tests/`: plugin tests.
- **Fixtures** (`packages/fmql/tests/conftest.py`):
  - `make_workspace`: a factory that writes `{relpath: frontmatter | {frontmatter, body}}` under `tmp_path/ws` and returns a `Workspace`.
  - Named workspaces built with it: `project_pm_ws`, `cycles_ws`, `paths_refs_ws`, `obsidian_vault_ws`, `null_partition_ws`.
  - An autouse fixture clears the search-registry cache around each test.
  - `packages/fmql/tests/cli/conftest.py` provides `write_blocked_ws`.
  - The on-disk tree `packages/fmql/tests/fixtures/project_pm/` is used by `test_parser_serialize.py`, `test_public_api.py` and `test_yaml_io.py`.
- **`fmql-semantic` tests.**
  - The conftest skips the suite without sqlite-vec.
  - It patches `litellm.aembedding` and `litellm.arerank` with deterministic fakes (hash-based 8-dimension vectors, in `tests/fakes/`).
  - It puts `tests/` on `sys.path` so that `fakes` can be imported.
- **Coverage.** CI fails `fmql` below 84% coverage (`make cov` does the same). `fmql-semantic`'s threshold is 0.
- **Task reports.** Each report in `STATUS.md` / `docs/changelog/` lists the tests a change added and the pass counts from `make test`.

## Where the documents and the code differ

These facts were found while reading. The code is what holds.

- **`docs/design.md`** shows parts of the design that do not exist:
  - a `File` class with `f.set(...)` and similar methods;
  - `q.where(...).set(...)` writing directly;
  - an old qlang CLI (`fmql query ./project 'status = "active"'`);
  - `fmql[semantic]` extras;
  - "Status: Design phase".

  The code has no `File` class, edits return an `EditPlan` that must be applied, and the CLI takes Cypher.
- **`docs/plugins.md`** gives `fmql index [OPTIONS] WORKSPACE` and `fmql index list-backends`. The CLI has `fmql index -w ROOT` and a top-level `fmql list-backends`.
- **`docs/fmql-semantic.md`** has more mismatches:
  - It lists flags (`--model`, `--dense-only`, `--no-rerank`, `--env PATH`, `--fields`) that do not exist. They are passed as `--option model=…`, `--option dense_only=true`, `--option no_rerank=true`, `--option env=PATH`, and `--field` (repeatable).
  - It says the final index write is atomic (temp file, then rename). The code writes the SQLite file in place and commits after each batch.
- **`packages/fmql/README.md`:**
  - **Resolver precedence.** The README says `--resolver` takes precedence over `WORKSPACE.md`. In a Cypher MATCH relation, a per-field resolver from `WORKSPACE.md` wins (see "Contracts").
  - **`today()`.** One example (`fmql update '… t.due_date < today() …'`, near line 609) uses `today()`, which does not parse. The README's own value list requires the offset form, `today+0d`.
  - **Setup command.** The Development section says `uv sync --extra dev`; `dev` is a dependency group, not an extra.
- **Error text in the code.** `fmql update`'s messages point to `fmql cypher`, which no longer exists; it was folded into `fmql query` in 0.3.0.
- **`conformance.py`.** Its docstring refers to `docs/plugins_arch.md`, which does not exist; the document is `docs/plugins.md`.

## What could not be determined

- **Compatibility with older `fmql` versions.** `fmql-semantic` declares `fmql>=0.3.0`, but its suite runs against the workspace copy (0.3.0 plus later commits). `test_fmql_names.py` checks the names the plugin imports against those in 0.3.0, but the released fmql from PyPI is never run against the suite.
- **Real providers.** Nothing in the repository talks to a real embedding or rerank provider. The tests use fakes, so the shapes of real LiteLLM responses are trusted, not checked.
- **Windows and Python 3.12/3.13.** Nothing runs on Windows. Behaviour there (the `/dev/tty` prompt, path handling) is unknown. 3.12 and 3.13 are covered in `stack.md`.
- **GitHub settings.** Branch protection, tag rules, labels and the `pypi` environment are configured on GitHub, not in the repository.
- **Task plans.** The task reports point to plans in `~/.claude/plans/`, outside the repository, so those plans were not read.
- **`.wanda/runs/` and `.wanda/server/`** belong to Wanda IDE and were not examined.
- **The test suites were not run here.** The tests stage covers them. The facts above about resolver precedence, keyword rejection inside string literals, hidden-folder scanning and `today()` come from running the CLI against throwaway workspaces, which were deleted afterwards.
