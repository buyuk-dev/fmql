# Documents

This file lists FMQL's own documents that describe the system, and each place where one says something the code does not do. It was written on 2026-12-15 by reading each document against the code, and by running `.venv/bin/fmql` against throwaway workspaces under `/tmp` (deleted afterwards) wherever reading alone could not settle a claim. Where this file says "run", the behaviour was seen that way.

The code is what holds. For each document that differs, one draft spec in `spec/` asks for the document to be brought in line, with no change to the code. Where the code may be the one at fault, the spec says so and asks a person to decide.

## The documents at a glance

| Document | What it is | Differences | Spec |
|---|---|---|---|
| `README.md` (root) | Symlink to `packages/fmql/README.md` | (see below) | (see below) |
| `packages/fmql/README.md` | Core README; also the PyPI page of `fmql` | 11 | `spec/0008-align-the-fmql-readme-with-the-code.md` |
| `packages/fmql/skills/fmql/SKILL.md` | Agent skill for the `fmql` CLI | 8 | `spec/0009-align-the-fmql-agent-skill-with-the-cli.md` |
| `packages/fmql-semantic/README.md` | Plugin README; also the PyPI page of `fmql-semantic` | 2 | `spec/0010-align-the-semantic-readme-with-the-cli.md` |
| `packages/fmql-semantic/skills/fmql-semantic/SKILL.md` | Agent skill for semantic search | 7 | `spec/0011-align-the-semantic-skill-with-the-cli.md` |
| `docs/design.md` | Design overview: the idea, examples, package shape | 7 | `spec/0012-align-docs-design-md-with-the-code.md` |
| `docs/plugins.md` | Design of the search plugin system (began as the 0.2.0 spec) | 7 | `spec/0013-align-docs-plugins-md-with-the-code.md` |
| `docs/fmql-semantic.md` | Design of the semantic backend (began as its spec) | 8 | `spec/0014-align-docs-fmql-semantic-md-with-the-code.md` |
| `docs/monorepo.md` | How the repository holds its packages, versions and releases | 2 | `spec/0015-align-docs-monorepo-md-with-the-repository.md` |
| `docs/roadmap.md` | Snapshot of `docs/tasks/`, made by an `fmql` query | none against the code | none |
| `examples/README.md` | Guide to the sample vault and the graph viewer | 2 | `spec/0016-align-the-examples-readme-with-the-code.md` |
| `CLAUDE.md` | Contributing rules for agents | none | none |
| `packages/fmql/CHANGELOG.md` | Release notes of `fmql` | 4 entries wrong when written | `spec/0017-correct-the-fmql-changelog-entries.md` |
| `packages/fmql-semantic/CHANGELOG.md` | Release notes of `fmql-semantic` | none | none |
| `docs/decisions/` (20 ADRs) | Decision records | history | none |
| `docs/tasks/`, `docs/changelog/`, `STATUS.md` | Task specs and task reports | history and plans | none |

No open onboarding spec already covered any of these: the seven filed before this stage (`spec/0001`–`0007`) are regression-test specs. `spec/0002-regression-tests-for-workspace.md` pins today's resolver precedence and names the README's disagreement; `spec/0005-regression-tests-for-the-fmql-cli.md` pins two stale error messages (see "Stale text in the code").

## `README.md` (root)

A symlink to `packages/fmql/README.md` (`ls -l README.md`). Everything under the next heading applies to it. `docs/monorepo.md` describes it as a monorepo overview instead; that difference is listed under `docs/monorepo.md`.

## `packages/fmql/README.md`

The core package's README: installation, quickstart, CLI reference, query syntax, Python API, Cypher details, traversal and resolvers, wikilinks and markdown links, aggregation, editing, the fast YAML path, document I/O, writing a search backend, and development commands. It is `readme` in `packages/fmql/pyproject.toml`, so PyPI shows it.

Differences:

- **"From source" (line 39) and "Development" (line 748).**
  - Says: `uv sync  # or: pip install -e '.[dev]'`, and `uv sync --extra dev`.
  - Code: the root `pyproject.toml` has no `[project]` table, and `dev` is a dependency group (`[dependency-groups]`), not an extra. Run: `uv sync --extra dev --dry-run` fails with "Extra `dev` is not defined in any project's `optional-dependencies` table". CI runs `uv sync --group dev` (`.github/workflows/ci.yml`).
- **"Workspace-relative paths everywhere" (line 121).**
  - Says: on every surface, positional arguments and stdin alike, "a relative path is resolved against the current cwd".
  - Code: relative paths read on stdin are taken from the workspace root; only `serialize -w`'s positional path is taken from the current directory. `read_packet_ids_from_stdin` in `packages/fmql/src/fmql/cli/_paths.py` sets `effective_cwd = workspace_root`. Run: from `/tmp/x`, `printf 'tasks/t1.md\n' | fmql query - -w ws` printed `tasks/t1.md`; `ws/tasks/t1.md` printed nothing.
- **`WHERE` values (line 194).**
  - Says: values include "ISO dates (`2026-05-01`)".
  - Code: the grammar has no date literal (`value` in `packages/fmql/src/fmql/cypher/grammar.lark`). Run: `WHERE t.due = 2026-05-01` is a parse error; `WHERE t.due = "2026-05-01"` is a string and, comparisons being type-strict (`filters._comparable`), never matches a YAML date. Only the sentinels (`today+0d`, …) compare with dates. The code may be the one at fault; spec 0008 asks a person.
- **"Editing & safety" (line 609).**
  - Says: `… t.due_date < today() …`.
  - Code: `today()` is a parse error; the grammar takes `today+0d` (`DATE_OFFSET`).
- **Binary `+` (line 294) and "Portability tips" (line 329).**
  - Says: on an absent field, `SET t.tags = t.tags + "x"` "is a per-packet error".
  - Code: a null on either side gives null (`packages/fmql/src/fmql/cypher/expr.py`, around line 234). Run: the plan wrote an empty `tags:` and reported `1 changed`. The same table row and the 0.3.0 CHANGELOG ("`null` propagates") already say so.
- **`SET` with `RETURN` (line 286).**
  - Says: "the writes apply first, then `RETURN` projects against the post-write state (Neo4j ordering)".
  - Code: `compile_cypher_ast` (`packages/fmql/src/fmql/cypher/executor.py`) projects before any write. Run with `--yes`: after `SET t.status = "archived"`, `RETURN t.status` printed `active`; but `RETURN t --format json` printed the frontmatter read after the write. `packages/fmql/tests/test_cypher_set.py::test_set_with_return_runs_both` notes "Pre-apply". The code is inconsistent, so it may be at fault; spec 0008 asks a person.
- **Resolver precedence (line 417; also lines 139 and 388).**
  - Says: "`--resolver FLAG` (per-invocation) > Python `Workspace(...)` kwargs > `WORKSPACE.md` > built-in `path` default".
  - Code: an explicit resolver (`--resolver` with `--follow`, or on `subgraph`) wins; otherwise a field's binding (`Workspace(resolvers=)`, then `WORKSPACE.md`) beats the default resolver, which is what `--resolver` sets on `query` and `update`. Run: with `WORKSPACE.md` binding `dep: id`, `fmql query 'MATCH (a)-[:dep]->(b) RETURN a, b' --resolver path` followed the `id` binding. Contract in `architecture.md` ("`workspace` → resolvers"). Either side could be the intended one; spec 0008 asks a person.
- **"Directory links" (lines 522–523).**
  - Says: a directory with no index file "dangles with a generic 'matches no packet' warning".
  - Code: it gets the `directory_no_index` warning, `… resolves to directory '<dir>' but no index file found (tried: …)` (`packages/fmql/src/fmql/diagnostics.py`, around line 393; ADR 0017), as the README's own "Diagnostic kinds" shows. Run: seen with `--diagnose`.
- **"Formatting" (line 631).**
  - Says: "2-space mapping indent and 4-space sequence offset".
  - Code: `rt.indent(mapping=2, sequence=4, offset=2)` (`packages/fmql/src/fmql/yaml_io.py` line 111): the sequence indent is 4 and the dash offset 2.
- **"CLI reference" table (lines 105–115).**
  - Says: nine commands.
  - Code: `packages/fmql/src/fmql/cli/main.py` registers ten; `version` is missing.
- **Hero image alt text (line 12).**
  - Says: "cat a frontmatter task file, then run a Cypher-shaped `fmql update` …".
  - The GIF (`packages/fmql/docs/hero.gif`) shows `bat`, a semantic `fmql search` piped into `fzf -m`, an `fmql update` with its confirm prompt, then `git diff` (`design.md`, "README visuals"). This is a difference from an asset in the repository rather than from the code.

Checked and holding: the kwargs operator table (`filters._OPS`), null semantics in Cypher, `LIMIT` rules, virtual and pseudo-fields, the `+=` nesting rule, removed functions, wikilink, embed and markdown-link rules, the five diagnostic message texts, the `--fast` and `--strict` command lists, the invalid-scalar warning text, the `{header, body}` rules, and the "Writing a search backend" example.

## `packages/fmql/skills/fmql/SKILL.md`

Instructions for coding agents that drive the `fmql` CLI: when to use it, the commands, a Cypher cheatsheet, traversal, `describe`, bulk edits, search, output formats, workflows and gotchas. Not in the wheel; in the sdist (`infrastructure.md`).

Differences:

- **Line 40.** Says "Every command takes `--workspace/-w`". Code: `list-backends`, `version` and `deserialize` take none (`cli/cmd_index.py`, `cli/main.py`, `cli/cmd_serialize.py`).
- **Lines 78–79.** Says `IS NULL` is "field explicitly null" and `IS EMPTY` is "missing, null, or empty-sequence". Code: Cypher reads a missing field as null (`cypher.expr.packet_field`, ADR 0005), so `IS NULL` also matches missing fields (run: `WHERE t.priority IS NULL` returned packets with no `priority`); `IS EMPTY` also matches an empty string or map (`filters._not_empty`).
- **Line 81.** Says values include "ISO dates (`2026-05-01`)". Code: as for the README above.
- **Lines 172, 176, 245, 248.** Use `today()`. Code: a parse error.
- **Lines 115–118.** List the resolvers `path`, `uuid`, `slug`. Code: `id` exists too (`packages/fmql/src/fmql/resolvers.py`).
- **Line 164.** Says `describe` JSON gives `{field, types, sample_values, count}` per field. Code: run: one object with `root`, `packet_count`, `files_without_frontmatter`, `fields`; each field has `name`, `present_in`, `types`, `top_values` and `numeric_*`/`date_*` stats (`packages/fmql/src/fmql/describe.py`).
- **Lines 205 and 281.** Say that without a TTY an edit "will hang". Code: `confirm_prompt` (`packages/fmql/src/fmql/cli/_run.py`) prints `error: no terminal for confirmation; use --yes`, then `aborted.`, and the command exits 2. Run: seen with stdin from `/dev/null` and no terminal.
- **Line 284.** Says malformed frontmatter "is silently skipped". Code: skipped with `UserWarning: skipped <pid>: invalid YAML frontmatter: …` on stderr (`packages/fmql/src/fmql/workspace.py` line 72). Run: seen.

## `packages/fmql-semantic/README.md`

The plugin's README: what it does, install, configuration (environment variables, `--option` keys), use, indexing, model pinning, provider notes. PyPI shows it.

Differences:

- **"Use" (line 77).** Says `fmql index ./my-notes --backend semantic`. Code: `fmql index` takes no positional argument (`index_cmd` in `packages/fmql/src/fmql/cli/cmd_index.py`). Run: `Got unexpected extra argument (./ws)`.
- **Lines 57–60.** Say a dotenv file publishes "its non-`FMQL_*` keys" into `os.environ`. Code: every key, `FMQL_*` included, goes through `os.environ.setdefault` (`packages/fmql-semantic/src/fmql_semantic/config.py`, around line 156), as the 0.1.1 CHANGELOG entry says.

Checked and holding: precedence, variables and defaults, `--option` keys per kind, default index location, incremental builds, per-batch commits, model and dimension pinning.

## `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`

Instructions for coding agents that run semantic search: setup, the index-then-search workflow, flags, output, modes, rerank, cost and gotchas.

Differences:

- **Lines 57, 191, 207.** `fmql index ./vault --backend semantic`. Code: no positional workspace; `-w` (as above).
- **Lines 33, 36, 65–76, 86–98, 111–112, 124–125, 161, 183, 213.** Name flags that do not exist: `--model`, `--api-base`, `--api-key`, `--batch-size`, `--concurrency`, `--max-tokens`, `--env`, `--dense-only`, `--sparse-only`, `--rerank`, `--no-rerank`, `--reranker-model`. Code: `fmql index` and `fmql search` have only `--backend`, `-w`, `--out`/`--index`, `--filter`, `--field`, `--force`, `-k`, `--format`, `--option`, `--fast`, `--strict` (`cmd_index.py`); the plugin's settings are `--option` keys (`_BUILD_KEYS`, `_QUERY_KEYS` in `config.py`), and no key forces rerank on.
- **Lines 16 and 111.** Say dense search is "cosine similarity". Code: `vec0(embedding float[dim])` with sqlite-vec's default L2 metric (`storage/schema.py`), score `-distance` (`dense.py`).
- **Lines 106 and 145.** Show a snippet in each hit. Code: the backend never sets `snippet`; it is always null.
- **Line 19.** Names `rerank_top_n`. Code: `reranker_top_n` / `FMQL_RERANKER_TOP_N` (`config.py`).
- **Line 137.** Says `update` does not ingest "a stdin path list". Code: `fmql update '<query>' -` does (`packages/fmql/src/fmql/cli/cmd_update.py`, ADR 0019). Run: `fmql search … --format paths | fmql update '…' - --dry-run` diffed only the hits.
- **Line 44.** Sample `list-backends` row `semantic  indexed  0.1.0  fmql_semantic:SemanticBackend`. Code: run: `semantic	indexed	0.1.3	fmql_semantic.backend:SemanticBackend`.

## `docs/design.md`

The original design overview: the problem, design decisions, query and edit examples, a comparison table, a project-management use case, package shape and status. Parts were updated later (its `fmql update` examples are current), so it is treated as a living document.

Differences:

- **Lines 64–66.** CLI examples in the deleted bare-filter syntax with a positional workspace (`fmql query ./project 'status = "active" AND priority > 2'`, `fmql describe ./project`). Code: Cypher and `-w` (`packages/fmql/src/fmql/cli/`).
- **Lines 73–84.** A `File` class with `f.set(...)` and similar. Code: no such class (`packages/fmql/src/fmql/__init__.py`).
- **Lines 29, 88–100, 146–148.** Python edits shown as writing directly, and `due_date__lt=today` passing the function. Code: `.set()` and the rest return an `EditPlan` that writes only on `.apply(...)` (`packages/fmql/src/fmql/query.py`, `edits.py`); a function never compares with a date.
- **Line 111.** `today()`. Code: a parse error.
- **Line 27.** A search protocol `search(query: str) -> Iterable[PacketId]`. Code: `ScanSearch` and `IndexedSearch` (`packages/fmql/src/fmql/search/protocol.py`).
- **Line 156.** `fmql[semantic]`, `fmql[sqlite]` extras. Code: `packages/fmql/pyproject.toml` has no extras; semantic search is the `fmql-semantic` package.
- **Line 161.** "Status: Design phase". Code: built and released (`core-v0.3.0`).

## `docs/plugins.md`

The design of the search plugin system: principles, the two protocols and their types, entry points, the CLI, the `grep` backend, errors and testing. It began as the 0.2.0 implementation spec and keeps that spec's migration, checklist and open-question sections.

Differences:

- **Line 172.** `fmql index [OPTIONS] WORKSPACE`. Code: `--workspace/-w`, no positional.
- **Lines 208–214.** `fmql index list-backends`. Code: a top-level `fmql list-backends` (`packages/fmql/src/fmql/cli/main.py`).
- **Lines 204–205.** `fmql query --stdin 'status != "done" AND priority > 2'`. Code: no `--stdin` option and no bare filter syntax; `fmql query -` reads ids, and `fmql update '<Cypher>' -` filters them.
- **Lines 220–223.** grep matches "packet body + title" and returns hits "in workspace order". Code: body, then the frontmatter dumped as YAML, in sorted packet-id order (`packages/fmql/src/fmql/search/backends/grep.py`).
- **Lines 3 and 115.** A `SearchIndex` protocol; `packet_id` as "relative path or `uuid` field". Code: two protocols; packet ids are always workspace-relative paths.
- **Line 242.** Coverage "≥90%". Code: CI gates `fmql` at 84% and `fmql-semantic` at 0 (`.github/workflows/ci.yml`).
- **Lines 255 and 265.** Checklist names `fmql/cli/index.py`; the open question settles on "pipe" over `fmql query --search`. Code: `cli/cmd_index.py`, and `fmql query --search` exists.

## `docs/fmql-semantic.md`

The design of the semantic backend: dependencies, configuration, CLI surface, indexing, querying, index format, errors, testing, packaging and deliverables. It began as the plugin's spec.

Differences:

- **Lines 7–9.** Dependencies without `apsw` or the `progress` extra. Code: `packages/fmql-semantic/pyproject.toml` declares both; all SQLite access goes through apsw (`_sqlite.py`, ADR 0020).
- **Lines 13, 30–74, 81, 116–118, 142.** A positional `fmql index WORKSPACE`, and flags `--fields`, `--model`, `--api-base`, `--api-key`, `--batch-size`, `--concurrency`, `--max-tokens`, `--env`, `--rerank`, `--no-rerank`, `--dense-only`, `--sparse-only`, `--reranker-model`. Code: none exist; `-w`, `--field` and `--option` keys instead (`cmd_index.py`, `config.py`).
- **Line 96.** "Final write is atomic (write to temp file, rename on success)". Code: the SQLite file is written in place in WAL mode and committed after each batch (`storage/connection.py`, `backend.py`, `storage/writer.py`; `tests/test_build.py::test_partial_failure_leaves_prior_batch_committed`).
- **Lines 106 and 122.** "cosine search" and "cosine similarity if dense-only". Code: L2 distance, score `-distance`; sparse-only score is `-bm25`.
- **Lines 109 and 112.** `rerank_top_n`. Code: `reranker_top_n`.
- **Line 135.** A `packet_vectors` mapping table. Code: none; `packets.id` is the shared rowid (`storage/schema.py`).
- **Lines 149, 154, 155.** Fakes "registered as LiteLLM custom providers"; live smoke tests behind `FMQL_LIVE_TESTS=1`; coverage ≥90%. Code: `tests/conftest.py` patches `litellm.aembedding`/`arerank`; nothing reads `FMQL_LIVE_TESTS`; CI's gate is 0.
- **Line 142.** The missing-model error lists "example model strings". Code: it names the settings to use and the LiteLLM docs URL (`config.py`).

The "Deliverables" list (an Azure walkthrough, a troubleshooting guide, a blog post) is a plan, not a claim about the code.

## `docs/monorepo.md`

How the repository holds several packages: layout, uv workspace, independent versions, tag-driven releases, CI, changelogs, READMEs, issue labels and the one-time migration.

Differences:

- **Lines 11 and 59.** The root `README.md` is "a monorepo overview, links to packages". Repository: a symlink to the core README. Either may be the one wanted; spec 0015 asks a person.
- **Line 18 and lines 66–76.** `fmql-semantic` "lands in a later release"; the migration is described as work to do. Repository: `semantic-v0.1.0` to `semantic-v0.1.2` are tagged; the migration was commit `b270ea5`.

## `docs/roadmap.md`

A snapshot of `docs/tasks/`, refreshed by the query it gives (`fmql query 'MATCH (t) RETURN t.id, t.title, t.status, t.priority, t.phase ORDER BY t.priority, t.id' -w docs/tasks --format rows`, which runs). It is about tasks, not code, so no spec was filed. Its "Last updated: 2026-05-18" table lags the task folder: it leaves out tasks 0025, 0030 and 0036–0041 (all `todo` or `open`), and puts 0035 under "parser" where the task says `diagnostics`. Its `todo` tasks are indeed not in the code (no `_created`/`_updated` pseudo-fields, no mermaid format, no `Document` rename).

## `examples/README.md`

A guide to the sample vault `examples/vault_1/` and the graph viewer `examples/viewer.html`.

Differences:

- **Line 38.** `fmql query "MATCH (n) WHERE n._id = 'Index.md' RETURN n" --follow …`. Code: strings are double-quoted only (`ESCAPED_STRING`). Run: `error: cypher parse error: No terminal matches ''' …`, exit 2.
- **Line 8.** The vault "exercises every wikilink shape fmql understands". Code: fmql also parses embeds `![[X]]` and `#heading`/`^block` fragments (`packages/fmql/src/fmql/wikilinks.py`), none of which the vault has.

Checked and holding: the other five queries and the `subgraph` export, run from the repository root, give the edges described.

## `CLAUDE.md`

Contributing rules for agents: feature branches `feature/<feature-name>`, then `make format`, `make lint`, `make test`. The three targets exist in the `Makefile` and do what is implied. No difference.

## `packages/fmql/CHANGELOG.md`

Release notes, Keep a Changelog style, from 0.1.0 to 0.3.0. A changelog records what each release did, so entries the code has since moved past are history (for example 0.3.0's `--diagnose` on `subgraph`, removed later by ADR 0018). Four entries were wrong when written, checked against the `core-v0.3.0` tag:

- **`[0.3.0]` Added: "`:=` JSON operator on `fmql update`".** No grammar has had `:=` (`set_op: EQ | PLUS_EQ`); `:=` was `fmql set` syntax (task 0002), deleted in the same release.
- **`[0.3.0]` Added: `RETURN t, "active" AS status`.** No `AS` in the grammar.
- **`[0.3.0]` Added: `_id` as a "resolver-aware id".** `_id` aliases `_path` (ADR 0003).
- **`[0.2.0]` link `docs/plugins_arch.md`.** No such file in git history; the design is `docs/plugins.md`.

Not a difference, but noted: 23 commits since `core-v0.3.0` have no CHANGELOG entry and there is no "Unreleased" section (`infrastructure.md`).

## `packages/fmql-semantic/CHANGELOG.md`

Release notes from 0.1.0 to 0.1.3. Each entry checked matches the code (apsw switch, `__version__` from metadata, dotenv publishing every key, the 0.1.0 feature list). No difference.

## `docs/decisions/` (ADRs)

Decision records, each saying what was decided at the time. They are history: none gets a spec, whatever the code does now. All are `status: accepted`. For this file only 0001, 0003, 0008 and 0011 were opened, in part, and nothing in them contradicts the code; the others are cited above as the code and the other maps cite them.

| ADR | Title |
|---|---|
| 0001 | New `fmql query` is a merge of old query+cypher commands, not a strict rename |
| 0002 | Use `Query.cypher()` for seed parsing in subgraph and index commands |
| 0003 | `_id` aliases `_path` (workspace-relative path) |
| 0004 | Pseudo-fields bypass frontmatter shadowing |
| 0005 | Cypher `null` semantics ride on `packet_field`'s missing-to-None coercion |
| 0006 | Cypher `LIMIT` applies to `RETURN` projection, not bindings; `SET`/`REMOVE` are unaffected |
| 0007 | Cypher `RETURN` literals carry their source-form text as the column name |
| 0008 | Cypher subset diverges from Neo4j on `+=` semantics and function shortcuts |
| 0009 | Parser public surface: alias `serialize_packet` to `serialize`, default `pid` from path |
| 0010 | Document I/O: structured `{header, body}` shape and CLI surface choices |
| 0011 | Binary `+` type-mismatch errors route per-packet via a `kind="error"` EditOp |
| 0012 | Wikilinks as per-item dispatch in the edge enumerator, not a configurable resolver |
| 0013 | Embed wikilinks (`![[X]]`) as a sibling edge type, not unioned with mentions |
| 0014 | Markdown inline links fuse with wikilinks under `mentions` |
| 0015 | Markdown-link resolution is source-relative with leading-slash workspace-root |
| 0016 | Directory links resolve via a configured index-file list |
| 0017 | Markdown-link diagnostics are kind-specific |
| 0018 | `fmql subgraph` emits resolver-mismatch warnings unconditionally |
| 0019 | `-` as a CLI positional reads packet ids from stdin, not Cypher text |
| 0020 | fmql-semantic's apsw shim auto-begins a transaction on the first DML statement |

## Task specs and reports: `docs/tasks/`, `docs/changelog/`, `STATUS.md`

- `docs/tasks/` holds 42 task specs (`NNNN-<slug>.md`; two share 0038). They are plans, each with its own status, and describe work to do or done rather than the system; they were not checked against the code.
- `docs/changelog/NNNN.md` (18 files) and `STATUS.md` are task reports: records of finished work. History.

## Not covered

- `TODO.md` at the root is a local file, excluded by `.git/info/exclude`, not part of the repository.
- `WORKSPACE.md` (Wanda IDE settings) and `.wanda/architecture/` (these maps) belong to Wanda IDE.
- The markdown under `examples/vault_1/` and `packages/fmql/tests/fixtures/project_pm/` is data, not documentation.
- `LICENSE` files and `packages/fmql/docs/hero.gif` (an asset; its alt text is covered above).

## Stale text in the code

These are in the code, not in a document, so no documents spec covers them; changing them is a code change.

- `packages/fmql/src/fmql/cli/cmd_update.py` (lines 58 and 62): `fmql update`'s errors tell users to "use 'fmql cypher'", a command removed in 0.3.0. Pinned as a known bug by `spec/0005-regression-tests-for-the-fmql-cli.md` (ac-12).
- `packages/fmql/src/fmql/cli/_coerce.py` line 19: a list- or dict-shaped `--option` value gets "use ':=' for JSON parsing", a syntax no option accepts. Pinned by `spec/0005` (ac-7).
- `packages/fmql/src/fmql/search/conformance.py` line 5: the docstring cites `docs/plugins_arch.md`, which has never existed; the document is `docs/plugins.md`.
