# Tests

FMQL's tests are two pytest suites, one per package: `packages/fmql/tests/` for the core package and `packages/fmql-semantic/tests/` for the semantic search plugin. Neither suite needs a network, a service or a credential. All facts below were checked on 2026-12-15 against the local `.venv` (see `stack.md`).

## Frameworks

- **pytest** (>=8; 9.0.3 locally) runs every test. Each package's `pyproject.toml` sets `testpaths = ["tests"]` and `addopts = "-q"`. No pytest plugins are configured beyond pytest-cov, and no custom markers are registered.
- **pytest-cov** (>=5; 7.1.0 locally, with coverage 7.13.5) is used only by `make cov` and CI, not by `make test`.
- **`typer.testing.CliRunner`** drives the `fmql` command in-process (`fmql.cli.main.app`) in every CLI test.
- **`fmql.search.conformance`** (`packages/fmql/src/fmql/search/conformance.py`) is the project's own set of `assert_*` helpers that search backends run in their own tests.
- **Fakes, not mocks.**
  - `packages/fmql-semantic/tests/fakes/provider.py` holds `fake_aembedding`, `fake_arerank`, `FailingEmbedder` and `FailingReranker`.
  - `packages/fmql-semantic/tests/fakes/hashing.py` builds deterministic 8-dimension vectors from hashes.
  - `packages/fmql-semantic/tests/conftest.py` patches `litellm.aembedding` and `litellm.arerank` with the fakes for every test (autouse), so no test reaches a real provider.
  - Elsewhere, tests use `monkeypatch` to swap single functions, or plain stand-in classes such as `_FakeIndexed` in `packages/fmql/tests/test_search.py`.
- **Fixtures.**
  - `packages/fmql/tests/conftest.py`:
    - `make_workspace` writes `{relpath: frontmatter | {frontmatter, body}}` under `tmp_path/ws` and returns a `Workspace`.
    - Workspaces built with it: `project_pm_ws`, `null_partition_ws`, `cycles_ws`, `paths_refs_ws`, `obsidian_vault_ws`.
    - An autouse fixture clears the search-backend registry cache around every test.
  - `packages/fmql/tests/cli/conftest.py`: `write_blocked_ws`, a three-file `blocked_by` chain.
  - `packages/fmql-semantic/tests/conftest.py`: `tmp_location`, `ws_root` and `embed_model_env` (sets `FMQL_EMBEDDING_MODEL=fake/embed`).
  - On-disk fixture tree: `packages/fmql/tests/fixtures/project_pm/` (seven markdown files), read by `test_parser_serialize.py`, `test_public_api.py` and `test_yaml_io.py`.
- **Skips.**
  - `packages/fmql-semantic/tests/conftest.py` skips the whole `fmql-semantic` suite when sqlite-vec cannot be imported or its extension cannot be loaded.
  - `packages/fmql/tests/test_yaml_io.py` marks six tests `needs_libyaml` (`pytest.mark.skipif`), skipped when PyYAML was built without libyaml.
  - In this run nothing was skipped: sqlite-vec loaded and PyYAML has libyaml here.

## Types of tests and where they are

Every test is a plain `def test_<behaviour>()` function; there are no test classes. Many use `pytest.mark.parametrize` (37 uses), which is why the run counts more tests than there are functions.

| Type | Directory / files | What it does |
|---|---|---|
| Library unit and integration tests (core) | `packages/fmql/tests/test_*.py` (33 files) | Call library functions and classes directly. Most build a real workspace on disk under `tmp_path` and read and write real files; none write outside `tmp_path` (the fixture tree is only read). |
| CLI tests (end to end, in-process) | `packages/fmql/tests/cli/test_*.py` (17 files) | Invoke `fmql.cli.main.app` through `CliRunner` with arguments, stdin and a `tmp_path` workspace, then check stdout, stderr, the exit code and the files on disk. Named `test_<command>_cmd.py` or `test_<cli feature>.py`. |
| Search plugin API tests | `packages/fmql/tests/search/test_*.py` (4 files) | The registry (`test_registry.py`, with fake entry points), the `grep` backend (`test_grep_options.py`, `test_grep_frontmatter.py`) and its conformance run (`test_grep_conformance.py`). |
| Conformance (contract) tests | `packages/fmql/tests/search/test_grep_conformance.py`, `packages/fmql-semantic/tests/test_conformance.py` | Run the `fmql.search.conformance` helpers against the `grep` backend (scan helpers) and the `semantic` backend (indexed helpers). |
| Round-trip (golden byte) tests | `packages/fmql/tests/test_parser_serialize.py`, `test_edits_roundtrip.py`, `test_document_io.py`, `test_fast_write.py`, `test_yaml_io.py` | Check that unmodified files serialize back byte for byte and that edits keep comments, quoting, flow style, BOM, CRLF and EOF newlines. They compare against inline text and `packages/fmql/tests/fixtures/project_pm/`; there are no stored snapshot files. |
| Subprocess test | `packages/fmql/tests/test_yaml_io.py::test_without_libyaml_fast_calls_take_the_round_trip_path` | The only test that starts a process: it runs `sys.executable -c <script>` with libyaml hidden, to check the fast path falls back to ruamel. |
| Plugin tests (`fmql-semantic`) | `packages/fmql-semantic/tests/test_*.py` (11 files) | Pure-function unit tests (`test_fusion.py`, `test_textprep.py`, `test_config.py`) and integration tests against a real SQLite file with sqlite-vec and FTS5 and the fake LiteLLM (`test_build.py`, `test_storage.py`, `test_query_modes.py`, `test_reranker_fallback.py`, `test_info.py`, `test_conformance.py`, `test_extension_smoke.py`). `test_import.py` checks the version, the export and the `fmql.search_index` entry point. |

There are no snapshot-file tests, no property-based tests, no performance tests, no browser tests, and no tests that call a real model (no evals; see "Evals").

## Commands

All commands run from the repository root.

| What | Command |
|---|---|
| Both suites, one after the other (the project's test command; stops at the first failing package) | `make test` |
| Core suite only | `cd packages/fmql && uv run pytest` |
| Core CLI tests only | `cd packages/fmql && uv run pytest tests/cli` |
| Core search plugin API tests only | `cd packages/fmql && uv run pytest tests/search` |
| Core library tests only | `cd packages/fmql && uv run pytest tests --ignore=tests/cli --ignore=tests/search` |
| `grep` conformance tests | `cd packages/fmql && uv run pytest tests/search/test_grep_conformance.py` |
| `fmql-semantic` suite (including its conformance tests) | `cd packages/fmql-semantic && uv run pytest` |
| `semantic` conformance tests only | `cd packages/fmql-semantic && uv run pytest tests/test_conformance.py` |
| One test | `cd packages/fmql && uv run pytest tests/test_cypher.py -k <name>` |
| Core suite with coverage (fails under 84%) | `make cov` |
| What CI runs, per package (`<pkg>` = `fmql` or `fmql-semantic`, `<import_name>` = `fmql` or `fmql_semantic`, `<n>` = 84 or 0) | `cd packages/<pkg> && uv run pytest --cov=<import_name> --cov-report=term-missing --cov-report=xml:coverage.xml --cov-fail-under=<n>` |

Only `make test` was run for this document. The other lines are the same pytest invocations narrowed to a folder or file.

## The run

- **What was run.** `make test`, once, from the repository root, under `/usr/bin/time -p`. Nothing was excluded: the project has no evals, and the only model calls (LiteLLM embedding and rerank, in `fmql-semantic`) are replaced by fakes in every test.
- **Result.** Exit code 0.
  - `cd packages/fmql && uv run pytest`: `1077 passed in 2.98s`.
  - `cd packages/fmql-semantic && uv run pytest`: `57 passed in 1.58s`.
  - 1134 tests in all; none skipped.
- **Environment it needed.** No service, credential, device or network. sqlite-vec loaded from its wheel, and PyYAML here has libyaml, so the skip conditions above did not apply.

## Failed tests

None. Every test passed.

## How long the run took

- **Wall clock:** 14.57 s for the whole `make test` (`real 14,57`, `user 4,14`, `sys 7,52` from `time -p`).
- **Inside pytest:** 2.98 s for the core suite and 1.58 s for `fmql-semantic`, as pytest reported them. The remaining ~10 s is outside pytest's own timing: the two `uv run` start-ups and interpreter start-up.

## Tests per component

Components are those in `architecture.md`. `make test` reports no coverage, so this mapping comes from reading what each test imports and calls. Paths below are relative to `packages/fmql/tests/` unless they start with `packages/`.

### `docio`

- `test_parser.py`: `parse`, `parse_file`, CRLF, BOM, empty frontmatter, bad YAML, invalid numbers and dates read as text, `strict`, missing closing fence.
- `test_parser_serialize.py`: byte-exact round trip on the fixture tree; CRLF, BOM, EOF newline, no-frontmatter files, synthesized frontmatter.
- `test_public_api.py`: the top-level `parse`, `parse_file` and `serialize` names, and the parse–mutate–serialize flow.
- `test_yaml_io.py`: round-trip against fast path value equality, libyaml fallback for unsupported text, invalid scalars on both paths, `dump_fast`, and the path taken without libyaml (subprocess).
- `test_fast_write.py`: fast reads give plain values; fast writes keep no formatting; a fast edit that changes no value leaves the file alone; `same_value`.
- `test_document_io.py`: `to_obj`/`to_json`/`to_yaml`, `from_obj`/`from_json`/`from_yaml`, the `{header, body}` rules (no header, empty header, unknown keys, wrong types), `deserialize_to_markdown`.
- CLI side: `cli/test_serialize_cmd.py`, `cli/test_deserialize_cmd.py`, `cli/test_fast_option.py`, `cli/test_strict_option.py`.

### `workspace`

- `test_workspace.py`: scanning, POSIX packet ids, glob, bad YAML skipped with a warning, `strict` scans, files without frontmatter, `rescan`, missing root.
- `test_config.py`: `load_workspace_config`, `build_resolvers_from_config`, `read_diagnose_flag`, `read_directory_link_indexes`, and how the `Workspace` kwargs override `WORKSPACE.md`.
- `test_resolvers.py`: the `path`, `uuid`, `slug` and `id` resolvers, `resolver_by_name`, `index_by_field` caching.
- `test_wikilinks.py`, `test_markdown_links.py`: parsing and resolving `[[X]]`, `![[X]]` and `[label](path)`, including directory links and `directory_link_indexes`.
- `test_traversal.py`, `test_traversal_wikilinks.py`, `test_traversal_markdown_links.py`: `traversal.follow` forward and reverse, depth, cycles, resolver choice, `mentions`/`embeds` edges (these also run Cypher MATCH over them). `edges.py` has no test file of its own; it is exercised through these and `test_subgraph.py`.
- `test_subgraph.py`, `test_subgraph_formats.py`: `collect_subgraph` and the `raw`/`cytoscape` formats.
- `test_diagnostics.py`, `test_diagnostics_wikilinks.py`, `test_diagnostics_markdown_links.py`: `diagnose_field`, `diagnose_wikilinks`, `diagnose_markdown_links`, every markdown-link miss kind, `emit_resolver_warnings`, `maybe_emit_warnings`.
- `test_describe.py`: `describe`, `format_text`, `format_json`.

### `query`

- `test_query.py`: `Query.all`, `where`, `follow`, immutability, `order_by`, `OrderKey` validation, edit sinks.
- `test_filters.py`: the `where` operators (see "Undercovered components" for the ones missing) and type-strict comparison.
- `test_aggregation.py`: `group_by` and `GroupedQuery` (`groups`, `count`, `sum`, `avg`, `min`, `max`, `aggregate`).
- `test_edits_ops.py`, `test_edits_plan.py`, `test_edits_roundtrip.py`: edit ops (`set`, `remove`, `rename`, `append`, `toggle`), `plan_*` functions, `EditPlan` `preview`/`dry_run`/`summary`/`apply` with `confirm_fn`, per-file error isolation, formatting kept on edit.
- `test_fast_write.py`: `EditPlan` with `fast`.
- `test_dates.py`: `today`, `now`, `resolve_sentinel`, `is_sentinel`.
- `test_search.py`: `Query.search` as a filter stage, with `grep` and with fake indexed backends.

### `cypher`

- `test_cypher.py`: parsing (hops, variable length, labels, WHERE, RETURN, ORDER BY, LIMIT, backtick fields, keyword case), the rejected constructs, execution (`compile_cypher`), null handling, `Query.cypher`.
- `test_cypher_expr.py`: value expressions, `resolve()`, `field()`, `NOT`, list broadcast, virtual fields `path`, `filename`, `slug`.
- `test_cypher_set.py`, `test_cypher_remove.py`, `test_cypher_listcomp.py`: SET, `+=`, `+`, REMOVE, list comprehensions, pseudo-fields `_id`/`_path`, conflicts, per-packet type errors.
- `test_traversal_wikilinks.py`, `test_traversal_markdown_links.py`: MATCH over `mentions`, `embeds` and frontmatter link fields.
- CLI side: `cli/test_query_cmd_cypher.py`, `cli/test_query_cmd.py`, `cli/test_update_cmd.py`.

### `search`

- `test_search.py`: the `grep` backend and `get_backend`.
- `search/test_registry.py`: `discover_backends`, isolation of a broken plugin (stderr line), `get_backend`, `clear_cache`.
- `search/test_grep_options.py`, `search/test_grep_frontmatter.py`: `regex`, `case_sensitive`, unknown options, `k`, frontmatter searched as YAML.
- `search/test_grep_conformance.py`: the four scan conformance helpers.
- The five indexed conformance helpers run only from `packages/fmql-semantic/tests/test_conformance.py`.

### `cli`

| Command or helper | Test files |
|---|---|
| `query` | `cli/test_query_cmd.py`, `cli/test_query_cmd_cypher.py`, `cli/test_query_cmd_wikilinks.py`, `cli/test_query_cmd_markdown_links.py`, `cli/test_query_stdin.py`, `cli/test_workspace_resolution.py` |
| `update` | `cli/test_update_cmd.py`, `cli/test_update_stdin.py`, `cli/test_workspace_resolution.py` |
| `subgraph` | `cli/test_subgraph_cmd.py` |
| `describe` | `cli/test_describe_cmd.py`, `cli/test_workspace_resolution.py` |
| `search` | `cli/test_search_cmd.py` |
| `index`, `list-backends` | `cli/test_index_cmd.py` |
| `serialize`, `deserialize` | `cli/test_serialize_cmd.py`, `cli/test_deserialize_cmd.py` |
| `version` | `cli/test_query_cmd.py::test_version_cmd` |
| `--fast`, `--strict` on every command | `cli/test_fast_option.py`, `cli/test_strict_option.py` |
| `_paths.py` (path normalisation, stdin packet ids) | `cli/test_paths.py` |
| Removed commands (`cypher`, `set`, `append`, `remove`, `rename`, `toggle`) | `cli/test_query_cmd.py::test_cypher_command_removed`, `cli/test_workspace_resolution.py` |

### `semantic`

All in `packages/fmql-semantic/tests/`:

- `test_config.py`: precedence of environment, dotenv and options; dotenv keys copied into `os.environ`; unknown options per kind; value coercion; model requirements; `dense_only`/`sparse_only` exclusion.
- `test_build.py`: incremental builds, re-embedding only edited packets, deletions, a failed batch leaving earlier batches committed, `force`.
- `test_storage.py`: tables created, `format_version` mismatch (`IndexVersionError`), `force` dropping tables, `embedding_model` mismatch (`BackendUnavailableError`).
- `test_query_modes.py`: hybrid, sparse-only (no embedding calls), dense-only (no FTS), empty query, rerank changing order, `no_rerank`.
- `test_reranker_fallback.py`: rerank failure falls back to RRF; `rerank_required` raises.
- `test_fusion.py`: RRF.
- `test_textprep.py`: field choice, document text, truncation and its single warning, content hash.
- `test_info.py`: `info` without a location, with a missing file, with a real index; `default_location`; `parse_location`.
- `test_conformance.py`: the five indexed conformance helpers.
- `test_extension_smoke.py`: sqlite-vec loads through `_sqlite.py`.
- `test_import.py`: `__version__`, `SemanticBackend` export, entry point discovered.

### `viewer`

No tests. Nothing in either suite opens or loads `examples/viewer.html`.

## Undercovered components

Each item below is a part of the interface or a contract in `architecture.md` that no test exercises, found by reading the tests.

### `docio`

- **Contract "`docio` ↔ disk", parse errors:** frontmatter that is valid YAML but not a mapping (a list or a scalar) raises `ParseError("frontmatter must be a YAML mapping, …")`. `test_parser.py::test_invalid_yaml_raises` covers only YAML that does not parse.

### `workspace`

- **Interface, `Workspace` scanning:** the glob also scans files in hidden folders (`.x/y.md`). No test has a hidden folder.
- **Contract "`workspace` → resolvers", what `--resolver` sets on each command:**
  - In a Cypher MATCH relation, a field's resolver from `WORKSPACE.md` wins over `--resolver`. Only the `--follow` case, where `--resolver` wins, is tested (`cli/test_query_cmd.py::test_query_cli_resolver_overrides_workspace_md_binding`).
  - `fmql update --resolver` (sets the workspace's `default_resolver`) has no test.

### `query`

- **Interface, `Query` builder:**
  - `Query.rename(...)` and `Query.toggle(...)`. Only the underlying `plan_rename`/`plan_toggle` are tested.
  - `Query.where_expr(...)` and `Query.order_by_keys(...)`.
  - `Query.search(..., location=...)` with an explicit location (only `default_location` is tested).
- **Interface, `where` operators:** `gte`, `lte` and `not` (`field__gte=`, `field__lte=`, `field__not=`).
- **Interface, `EditPlan.apply`:**
  - `apply(confirm=True)` without `confirm_fn`, which calls `fmql.cli._run.confirm_prompt` and reads `/dev/tty`.
  - `apply(preview_out=...)`.
- **Interface, `dates.resolve_sentinel`:** the units `s`, `m` and `h`, and offsets on the `now` base. Only `d` and `w` on `today` are resolved in a test (`is_sentinel("now+1h")` only checks the shape).
- **Contract "`query` → `search`":** `k = len(workspace)` is passed to the backend, and results stay in packet-id order with scores dropped. `test_search.py::test_query_search_indexed_with_default_location` records `k` but does not assert it, and no test returns hits out of packet-id order.

### `cypher`

- **Interface, the language:**
  - The comparison operators `>=` and `<=` in WHERE.
  - Variable-length relations `*n` (exact) and `*..b` (upper bound only). Only `*` and `*a..b` are tested.
- **Interface, `_check_unsupported`:**
  - Rejection of `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`. The parametrized `test_cypher.py::test_unsupported_constructs_raise` covers the others.
  - Rejection of an upper-case keyword inside a string literal (`WHERE n.title = "CALL me"` fails with `CALL is not supported`).

### `cli`

- **Interface, `fmql index`:** any successful build. `cli/test_index_cmd.py` only checks that a scan backend and an unknown backend are rejected. Untested:
  - the options `--out`, `--filter`, `--field`, `--force`, `--option` and `--format text|json`;
  - the text output (five lines) and the JSON output (`IndexStats` fields plus `location`).
- **Contract "`cli` → indexed backend: `fmql index`":** the call order (options parsed, `--field` into `options["fields"]`, `--force` into `options["force"]`, packets from `--filter` sorted by id, `--out` or `default_location`, `parse_location`, `build`), `BackendKindError` when no location can be found, and a backend `ValueError` becoming `error: …` with exit 2.
- **Contract "`cli` → backend: `fmql search`", indexed backends:** `--index LOC`, `default_location(Workspace(-w))` when only `-w` is given, and `BackendKindError` otherwise. `cli/test_search_cmd.py` runs only the `grep` scan backend.
- **Contract "`cli` → indexed backend", `--option` coercion (`cli/_coerce.py::coerce_value`):** quoted text, `null`/`none`, integers, floats, `YYYY-MM-DD` dates and the rejection of values starting with `[` or `{`. Only `case_sensitive=true` and a value with no `=` are tested.
- **Interface, `fmql query --index-location LOC`.**
- **Interface, `fmql update --resolver` and `fmql update --diagnose`.**
- **Interface, `fmql subgraph --follow` repeated** (several fields in one call). The library side is tested (`test_subgraph.py::test_multi_field_traversal`).
- **Contract "`cli` → `fmql list-backends`":** the JSON row `{…, loaded: false, error}` for a backend that fails to load.
- **Contract "`cli` → users: errors and exit codes":**
  - Exit 1 when every file in an edit plan errors. No test asserts `exit_code == 1`.
  - Exit 2 with `aborted.` when the user declines the confirm prompt.
  - The confirm prompt without a terminal (`error: no terminal for confirmation; use --yes`). Every CLI test that writes passes `--yes` or `--dry-run`.
  - `FMQL_DEBUG` re-raising with a traceback on `index` and `search`.

### `semantic`

- **Contract "`semantic` → LiteLLM":**
  - `api_base` and `api_key` passed to `litellm.aembedding`, and reused for `litellm.arerank`. No test checks the arguments the fakes receive.
  - Reading a rerank result's `score` when `relevance_score` is absent (the fake always returns `relevance_score`).
- **Interface, query options:** `fetch_k` and `reranker_top_n`.
- **Interface, scores per mode:** no test asserts the score values (`-distance` for dense-only, `-bm25` for sparse-only, the RRF score for hybrid, the reranker's score when reranked), or that `snippet` is always `None`.
- **Contract "`semantic` ↔ disk", opening:**
  - Writable connections setting `PRAGMA journal_mode=WAL` and `synchronous=NORMAL`.
  - The sqlite-vec extension not being loaded on a sparse-only query.
- **Interface, `progress.py`:** the optional tqdm progress bar, and its no-op when tqdm is missing.
- **Interface, `fmql index --backend semantic` and `fmql search --backend semantic`:** the plugin is only ever called directly; no test drives it through the `fmql` CLI.
- **Contract "`semantic` → `fmql` (core)":** compatibility with the declared `fmql>=0.3.0`. The suite runs against the workspace copy (0.3.0 plus later commits). `test_fmql_names.py` checks that the names the plugin imports from `fmql` exist in 0.3.0, but nothing runs the suite on the released fmql.

### `viewer`

- **Interface:** opening `examples/viewer.html`, loading a `.cyjs`/`.json` file, and its layout, hide-isolated and search controls.
- **Contract "`cli` → `viewer`":** that the viewer reads `json.elements` (or the top-level object), labels nodes by `data.id` and edges by `data.field`. The producing side (`cytoscape` format) is tested in `test_subgraph_formats.py` and `cli/test_subgraph_cmd.py`; the viewer itself is not.

The `search` component has no gap of this kind: every part of its interface and every contract `architecture.md` names for it is exercised by at least one test.

## Evals

The project calls models: `fmql-semantic` has LiteLLM (`litellm>=1.40`) among its dependencies and sends text to an embedding model (`litellm.aembedding`, in `packages/fmql-semantic/src/fmql_semantic/embeddings.py`) and, when configured, to a rerank model (`litellm.arerank`, in `packages/fmql-semantic/src/fmql_semantic/reranker.py`). It sends no prompts to a generative model, and the core package calls no model.

The project has no evals: no test runs an embedding or rerank call against a real model and judges the result, and no folder, marker or command for evals exists. Every LiteLLM call in the tests goes to the fakes in `packages/fmql-semantic/tests/fakes/`, which check plumbing, not retrieval quality. There is no eval command.

## Prompts and agents no eval covers

The project has no agents in its code and no prompt templates. The model-facing parts and agent instructions, none of which an eval covers:

- **Indexed document text sent for embedding:** built by `packages/fmql-semantic/src/fmql_semantic/textprep.py` (first of `title`/`summary`/`name`, a blank line, the body, cut at `max_tokens × 4` characters).
- **Query text sent for embedding** in hybrid and dense-only search (`packages/fmql-semantic/src/fmql_semantic/backend.py`).
- **Rerank requests** (query plus candidate documents) sent through `litellm.arerank` (`packages/fmql-semantic/src/fmql_semantic/reranker.py`).
- **Agent skills**, instructions written for coding agents that use the CLI:
  - `packages/fmql/skills/fmql/SKILL.md`;
  - `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`.

  Nothing checks them against the code or against an agent's behaviour.
