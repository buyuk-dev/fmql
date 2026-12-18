# FMQL - Schemaless Markdown + YAML FrontMatter Query Language

A schemaless query engine and editor for directories of frontmatter (markdown + YAML) files.

[![PyPI](https://img.shields.io/pypi/v/fmql.svg)](https://pypi.org/project/fmql/)
[![CI](https://github.com/buyuk-dev/fmql/actions/workflows/ci.yml/badge.svg)](https://github.com/buyuk-dev/fmql/actions/workflows/ci.yml)
[![Python](https://img.shields.io/pypi/pyversions/fmql.svg)](https://pypi.org/project/fmql/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

Point it at any directory of markdown/YAML files. Query with filters, traversal, aggregation, and graph patterns. Edit properties across single files or entire result sets. No configuration, no schema, no setup.

![fmql in motion: open a frontmatter task file with `bat`, run a semantic `fmql search` and pick tech-debt candidates from its results with `fzf`, run an `fmql update` that adds a `tech-debt` tag to them, showing its diff and confirm prompt, then review the change with `git diff`.](https://raw.githubusercontent.com/buyuk-dev/fmql/main/packages/fmql/docs/hero.gif)

## Installation

```bash
pip install fmql
```

### System-wide CLI via pipx

If you want `fmql` on your `PATH` across projects without managing a per-repo venv, use [`pipx`](https://pipx.pypa.io):

```bash
pipx install fmql
```

pipx installs `fmql` into an isolated environment and exposes the CLI on your shell. Search backends and other plugins register via Python entry points, so they must live in fmql's pipx env. Add them with `pipx inject` (not `pipx install` — plugin libraries have no CLI of their own):

```bash
pipx inject fmql fmql-semantic    # example: add the semantic search backend
```

### From source

```bash
git clone https://github.com/buyuk-dev/fmql.git
cd fmql
uv sync --group dev        # every package in the workspace, plus the dev tools
```

Requires Python 3.11+.

## Quickstart

CLI:

```bash
fmql query 'MATCH (t) WHERE t.type = "task" AND t.status != "done" RETURN t' -w ./notes
fmql query 'MATCH (t) WHERE t.due_date < today+0d RETURN t' -w ./project --format json
```

Every command takes `--workspace/-w` for the workspace root; if omitted, fmql uses the current working directory.

Python:

```python
from fmql import Workspace, Query

ws = Workspace("./notes")
q = Query(ws).where(type="task", status__ne="done")
for packet in q:
    print(packet.id)
```

### Use fmql as a frontmatter parser

If you only need a frontmatter-aware markdown parser — no workspace, no query
engine — `parse`, `parse_file`, and `serialize` are exposed at the top level:

```python
from pathlib import Path
from fmql import parse_file, serialize

doc = parse_file(Path("note.md"))
doc.frontmatter["status"] = "done"
Path("note.md").write_text(serialize(doc))
```

The first fence line after the opening one closes the frontmatter, so an
opening pair of fences with nothing between them is an empty frontmatter, and
any `key: value` lines after it belong to the body.

Round-trips preserve BOM, line endings, fence style, EOF newline, and YAML
quoting / key order on untouched fields. Use `parse(text, abspath=...)` when
you have the contents in memory rather than on disk.

## Features

- **Cypher query language** — `MATCH ... [WHERE ...] [SET|REMOVE ...] [RETURN ...] [ORDER BY ...] [LIMIT N]`, with virtual properties (`t.path`, `t.filename`, `t.slug`), list comprehensions, `+=`, unary `NOT`, and built-in functions (`resolve`, `field`).
- **Python kwargs API** — Django-style `field__op=value` with a full operator registry. Builds `Predicate` nodes directly; doesn't go through the Cypher grammar.
- **Bulk edits via Cypher** — `fmql update 'MATCH … [WHERE …] [SET …] [REMOVE …]'`. Every edit previews a unified diff and prompts before writing.
- **Format-preserving YAML** — round-trip via `ruamel.yaml`; edits preserve comments, key order, and quoting of untouched fields. `--fast` reads and writes plain values on libyaml instead, several times quicker (see [Fast reads and writes](#fast-reads-and-writes)).
- **Traversal** — `follow()` resolves reference fields (paths, UUIDs, slugs) forward or reverse, bounded or transitive.
- **Aggregation** — `group_by(...).aggregate(Count, Sum, Avg, Min, Max)`.
- **Describe** — workspace introspection: observed fields, types, distinct-value samples.
- **Pluggable search** — third-party backends register via Python entry points (`fmql.search_index`). Ships with a `grep` scan backend; third-party packages can add indexed backends (`fmql-fts`, `fmql-semantic`, …).

## Plugins

Official plugins live alongside core in the [fmql monorepo](https://github.com/buyuk-dev/fmql/tree/main/packages). Third-party plugins are discovered via the `fmql.search_index` entry-point group — see [Writing a search backend](#writing-a-search-backend).

| Package | PyPI | Description |
|---|---|---|
| [`fmql-semantic`](https://github.com/buyuk-dev/fmql/tree/main/packages/fmql-semantic) | [pypi.org/project/fmql-semantic](https://pypi.org/project/fmql-semantic/) | Hybrid semantic search backend: dense embeddings (LiteLLM + `sqlite-vec`), sparse BM25 (SQLite FTS5), RRF fusion, optional reranking. |

## CLI reference

| Command | Purpose | Example |
|---|---|---|
| `query` | Run a Cypher query against a workspace | `fmql query 'MATCH (t) WHERE t.status = "active" RETURN t' -w ./project` |
| `describe` | Workspace introspection | `fmql describe -w ./project` |
| `update` | Pattern-match and edit packets (`MATCH ... [SET\|REMOVE]`) | `fmql update 'MATCH (t) SET t.depends_on = field(resolve(t.depends_on, "slug"), "slug")' -w ./project` |
| `subgraph` | Reachability closure around seed packets as `{nodes, edges}` JSON | `fmql subgraph 'MATCH (t) WHERE t.uuid = "task-1" RETURN t' -w ./project --follow blocked_by` |
| `search` | Run a search backend against a workspace/index (`grep` matches the body, then the frontmatter as YAML lines such as `status: done`) | `fmql search 'alice' -w ./project` |
| `index` | Build an index for an indexed backend | `fmql index --backend semantic -w ./project --out ./project/.fmql/semantic` |
| `list-backends` | Enumerate discovered search backends | `fmql list-backends` |
| `serialize` | Emit a single document as `{header, body}` JSON or YAML | `fmql serialize notes/today.md --format json` |
| `deserialize` | Reconstruct markdown from `{header, body}` on stdin | `cat doc.json \| fmql deserialize --format json > notes/today.md` |
| `version` | Print the fmql version | `fmql version` |

Workspace commands (`query`, `describe`, `update`, `subgraph`, `search`, `index`) take `--workspace/-w ROOT` (default: cwd). `serialize` optionally accepts `-w` to enforce that the positional path lives inside the given workspace; without `-w` it opens the file directly. `deserialize` reads a single markdown document from stdin and takes no workspace flag. There are no longer any `set / append / remove / rename / toggle` commands — bulk edits go through `fmql update` with a Cypher pattern (see [Editing via update](#editing-via-update)).

### Workspace-relative paths everywhere

CLI paths are workspace-relative on every surface — positional args, paths piped on stdin, and packet ids emitted on stdout. An absolute path inside the workspace is rewritten as a workspace-relative POSIX string, and an absolute path outside errors cleanly. A relative path is read in the frame of where it came from: a relative path read on stdin (as by `fmql query -` or `fmql update '…' -`) is taken from the workspace root, the same frame as the packet ids fmql emits, while a relative path given on the command line to `fmql serialize -w` is taken from the current folder, as the shell would. This lets you pipe path lists between commands regardless of where each command is run from.

```bash
# `-` as the positional reads packet ids (one per line) from stdin
fmql query 'MATCH (t) WHERE t.status = "active" RETURN t' -w ./project --format paths \
  | fmql query - -w ./project

# `update` accepts a trailing `-` that constrains the MATCH set to stdin ids
fmql query 'MATCH (t) WHERE t.priority > 2 RETURN t' -w ./project --format paths \
  | fmql update 'MATCH (t) SET t.status = "escalated"' - -w ./project --yes
```

Blank lines and `#` comments are ignored on stdin, so annotated path lists work directly. Paths inside the workspace that reference no packet are silently dropped (consistent with `IdSetStage`); paths outside the workspace fail with exit code 2. See [ADR 0019](../../docs/decisions/0019-cli-stdin-dash-reads-packet-ids.md) for the rationale.

Common flags:

- `--format {paths,json,rows}` — output format on `query`. Default infers from the query: `paths` when `RETURN` is a single packet variable (e.g. `RETURN t`), otherwise `rows`. `paths` requires a single packet variable in `RETURN`.
- `--follow FIELD`, `--depth N|'*'`, `--direction {forward,reverse}`, `--include-origin` — traversal on `query` and `subgraph` (chained after the `MATCH` result; requires `RETURN` to be a single packet variable).
- `--resolver {path,uuid,slug,id,key}` — on `query` and `update`, the default resolver of a `MATCH` relation, so a field's binding in `WORKSPACE.md` wins over it; with `--follow` on `query`, and on `subgraph`, the resolver of the walk, so it wins there. On `subgraph` it resolves only the walk of the `--follow` fields, never a `MATCH` relation in its query (see [Resolver order](#resolver-order)).
- `--format {raw,cytoscape}` — output shape for `subgraph` (default `raw`).
- `--search QUERY`, `--index NAME`, `--index-location LOCATION` — pluggable search stage on `query` (backend default: `grep`).
- `--limit N` — on `query`: cap output rows. With an in-query `LIMIT`, the more restrictive cap wins.
- `--diagnose` — on `query`: emit stderr `warning:` lines for reference values the active resolver could not match, or (the `key` resolver) matched in more than one document. Off by default; costs one extra workspace scan per relationship field. Enable globally for a workspace via `fmql.diagnose: true` in `WORKSPACE.md`. `subgraph` emits the same warnings unconditionally (no flag — edge traversal is its whole purpose).
- `--dry-run`, `--yes` — preview or auto-confirm on `query` / `update` when the query has a `SET` or `REMOVE`.
- `--fast` — on every command that reads or writes files (`query`, `update`, `describe`, `subgraph`, `search`, `index`, `serialize`, `deserialize`): read and write frontmatter on the fast path. Much quicker and the values are the same, but a write does not keep comments, quoting, one-line lists or indentation (see [Fast reads and writes](#fast-reads-and-writes)).
- `--strict` — on every command that reads files (`query`, `update`, `describe`, `subgraph`, `search`, `index`, `serialize`, `deserialize`): a value shaped like a number or date that is not a valid one is an error, so a scan skips its file (see [Invalid numbers and dates](#invalid-numbers-and-dates)).

Run `fmql <command> --help` for the full flag list on any command.

## Query syntax

`fmql query` and `fmql update` both speak the same Cypher subset.

```
MATCH (a)-[:field]->(b)                 # single hop
MATCH (a)-[:field*]->(b)                # transitive
MATCH (a)-[:field*1..5]->(b)            # bounded depth
MATCH (a)-[:blocked_by*]->(a)           # cycle detection
WHERE a.status = "active" AND b.priority > 2
SET a.status = "archived", a.label = b.title
REMOVE a.draft_notes
RETURN a
RETURN a, b
RETURN a.title
RETURN a.title, "|", b.title            # string and number literals project as
RETURN a.title, 1                       # constant columns; column name is the
                                        # literal source form ('"|"', '1', '-3.14')
RETURN count(a)
ORDER BY a.priority DESC [NULLS LAST]   # sort returned rows; keys may reference
                                        # any bound variable, not just RETURN items
LIMIT 10                                # cap returned rows; applies after ORDER BY
```

Node labels parse but are ignored (schemaless). `ORDER BY` supports multiple comma-separated keys (`var` or `var.field`) with per-key `ASC`/`DESC` and optional `NULLS FIRST` / `NULLS LAST`; default nulls policy matches SQL (`ASC` → nulls last). `LIMIT N` requires a `RETURN`, takes a non-negative integer, and is applied after `ORDER BY` so it picks the top-N. `LIMIT 0` returns no rows; `SET`/`REMOVE` writes still apply to all matched bindings.

`RETURN` items can be variable references (`a`), property accesses (`a.title`), `count(...)`, or string / number literals (`"|"`, `1`, `-3.14`). A literal projects as a constant column on every row — useful for separators, inline labels, or constant tags. The column name is the literal's source form, so duplicate literals produce duplicate column names just like duplicate property accesses do.

### `WHERE` operators

Logical: `AND` / `OR` / `NOT` / `( ... )` (case-insensitive).

```
= != <> > >= < <=
CONTAINS         — substring match on strings/lists
MATCHES          — regex match on strings
IN [v1, v2]      — membership test
NOT IN [v1, v2]  — negated membership test
IS EMPTY         — field missing or empty
IS NOT EMPTY
IS NULL
IS NOT NULL
```

Values: quoted strings (`"active"`), numbers (`42`, `3.14`), booleans (`true`, `false`), `null`, and date sentinels with required offset (`today+0d`, `today-7d`, `now+1h`, `today+30d`).

`null` matches packets where the field is absent **or** explicitly set to YAML `null`/`~` — the same equivalence class as `IS NULL`. `t.f != null` and `t.f IS NOT NULL` are the inverse: they match only packets where the field is present and non-null. Inside `IN [...]` lists, `null` works the same way: `t.f IN [null, "x"]` matches packets where the field is absent, explicitly null, or equal to `"x"`.

Cypher in fmql has no date literal. A date field, such as `due: 2026-12-01`, can be compared only with `today`, `yesterday` or `tomorrow` with a `d` or `w` offset, such as `today+0d`. `now`, or an `s`, `m` or `h` offset, gives a date and time, so `t.due < now+1d` is not a date comparison and matches nothing. `2026-05-01` does not parse, and a quoted `"2026-05-01"` is a string that never equals a date.

```bash
fmql query 'MATCH (t) WHERE t.status = "active" AND t.priority > 2 RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.due_date < today+0d AND t.status != "done" RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.tags CONTAINS "urgent" OR t.priority >= 3 RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.status IN ["todo", "in_progress"] RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.assigned_to NOT IN [null, "alice"] RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.assigned_to IS NOT NULL RETURN t' -w ./project
fmql query 'MATCH (t) WHERE NOT (t.assigned_to IS EMPTY) RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.title MATCHES "^\\[WIP\\]" RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.`org-type` = "school" RETURN t' -w ./project
fmql query 'MATCH (a)-[:blocked_by*]->(a) RETURN a' -w ./project
fmql query 'MATCH (a)-[:belongs_to]->(e) WHERE e.type = "epic" RETURN a, e' -w ./project
```

Frontmatter keys with hyphens, dots, spaces, or other non-`[A-Za-z0-9_]` characters can be backtick-escaped (matches Neo4j's escape syntax), e.g. `` t.`org-type` ``, `` t.`last modified` ``, `` t.`日本語` ``. Bare identifiers continue to work unchanged; backticks are an optional escape, never required, and apply only to the field-name slot after a `.`.

### Python kwargs API

The Python API does not go through the Cypher grammar — it builds `Predicate` nodes directly from `field__op=value` kwargs.

| Operator | Matches when field value… |
|---|---|
| `eq` (default) | equals the expected value (booleans stay distinct from ints) |
| `ne` / `not` | is present and does not equal |
| `gt`, `gte`, `lt`, `lte` | is a comparable type and ordered accordingly |
| `in` | is in the given list/tuple/set |
| `not_in` | is present and not in the list |
| `contains` | is a string containing the substring, or a list containing the value |
| `icontains` | same as `contains`, case-insensitive for strings |
| `startswith`, `endswith` | string prefix / suffix match |
| `matches` | matches the given regex |
| `exists` | field is present (any value, truthy flag) |
| `not_empty` | field is present and not empty / zero-length |
| `is_null` | field value is explicitly `null` |
| `type` | field value's type name equals the expected (`int`, `str`, `list`, `date`, …) |

Type-honest: non-comparable values are silently excluded, not coerced. `priority > 2` matches packets where `priority` is an int > 2; packets where it's a string or missing are just not in the result.

```python
from fmql import Query, Workspace

ws = Workspace("./project")
Query(ws).where(status="active", priority__gt=2)
Query(ws).where(tags__contains="urgent")
Query(ws).where(status__in=["todo", "in_progress"])
Query(ws).where(assigned_to__not_empty=True)
Query(ws).where(title__matches=r"^\[WIP\]")
Query(ws).where(status="open").order_by("priority", desc=True)
Query(ws).order_by("status").order_by("priority", desc=True, nulls="last")
```

### Cypher details

#### Virtual properties

Every packet exposes three virtual properties derived from its workspace-relative path. They behave exactly like frontmatter fields in `WHERE`/`SET`/`RETURN`:

| Field | Value |
|---|---|
| `t.path` | workspace-relative POSIX path (e.g. `tasks/task-42.md`) |
| `t.filename` | basename including extension (e.g. `task-42.md`) |
| `t.slug` | filename without extension (e.g. `task-42`) |

```bash
# Filter by file identity in MATCH/WHERE.
fmql query 'MATCH (t) WHERE t.path = "tasks/task-42.md" RETURN t' -w ./project

# Use a virtual field on the right-hand side of SET.
fmql update 'MATCH (t) WHERE t.title IS EMPTY SET t.title = t.slug' -w ./project
```

Frontmatter keys take precedence — if a packet already has its own `path` field, that value wins.

For an identity that *cannot* be shadowed by frontmatter — useful when pinning a query to a specific document without adding bookkeeping fields — use the underscore-prefixed pseudo-fields:

| Field | Value |
|---|---|
| `t._path` | workspace-relative POSIX path; not shadowable by frontmatter |
| `t._id`   | stable packet identifier (currently aliased to `_path`)       |

```bash
fmql query 'MATCH (a)-[:links_to]->(b) WHERE a._path = "notes/inbox/today.md" RETURN b.title' -w ./notes
```

Pseudo-fields are read-only: `SET t._path = ...` and `REMOVE t._id` are rejected at validation time.

#### `SET` and `REMOVE` (bulk migrations)

`SET` rewrites frontmatter on matched packets, `REMOVE` deletes fields. Right-hand sides accept literals, qualified field references (`var.field`), function calls, list literals, list comprehensions, unary `NOT`, and binary `+`. A query may have `SET` only, `REMOVE` only, both, `RETURN` only, or any combination — when `SET`/`REMOVE` is paired with `RETURN`, the writes apply first, then `RETURN` projects against the post-write state (Neo4j ordering). Multiple bindings writing the same `(packet, field)` with different values is rejected as a conflict; `SET t.f = …` and `REMOVE t.f` on the same field is also rejected.

`SET` operators:

| Operator | Behavior |
|---|---|
| `SET t.field = expr` | Replace the field with `expr`. |
| `SET t.field += expr` | Append `expr` to the existing list, or initialize to `[expr]` when the field is absent. **Differs from Neo4j**: Cypher's `+=` is map-merge at the node level (`SET n += {prop: value}`); fmql's is list-append at the property level. See [Cypher subset — divergences from Neo4j](#cypher-subset--divergences-from-neo4j). |
| `SET t.field = expr1 + expr2` | Binary `+`. `list + list` extends; `list + scalar` appends; `scalar + list` prepends; `string + string` and `number + number` concat / add. A missing or null value on either side gives null, so against an absent field `SET t.tags = t.tags + "x"` writes an empty `tags:` (null), not `["x"]` — initialize-when-absent is unique to `+=`. Any other pair, such as `string + number`, two maps or two dates (a boolean adds only to a list), is an error, and only for that document: it is skipped and the other documents are still written. |
| `SET t.field = NOT t.field` | Boolean toggle (broadcasts element-wise over lists). |
| `SET t.field = [x IN t.list WHERE pred (\| projection)?]` | Neo4j-style list comprehension. Use it to filter or project list-valued fields. |

Built-in functions:

| Function | Purpose |
|---|---|
| `resolve(v)` | Resolve `v` via the workspace's default resolver → packet id. A field's binding in `WORKSPACE.md` does not apply here: name the resolver to use another. |
| `resolve(v, "<name>")` | Resolve via a specific resolver: `path`, `uuid`, `slug`, `id`, or `key`. |
| `field(pid, "<name>")` | Read frontmatter field `name` from packet `pid` (returns `None` if `pid` is `None` or the field is missing). |

When the first positional argument evaluates to a list, the call is broadcast element-wise (subsequent args stay scalar); unresolvable elements become `None` and are preserved in position.

Compose `field` and `resolve` for the common id-to-field migrations: `field(resolve(t.depends_on, "id"), "slug")` reads each `depends_on` value, looks up the packet whose `id` matches, and returns that packet's `slug` field.

Both `fmql query` (when `SET`/`REMOVE` is present) and `fmql update` accept `--dry-run` (preview the diff without writing) and `--yes` (skip the confirm prompt). Both also accept `--fast` (see [Fast reads and writes](#fast-reads-and-writes)).

#### Cypher subset — divergences from Neo4j

fmql's grammar borrows Cypher's surface syntax but targets a frontmatter graph rather than a Neo4j store. A few constructs read like real Cypher and mean something different. They are listed here so Neo4j muscle memory does not turn into silent footguns.

| Construct | Neo4j semantics | fmql semantics |
|---|---|---|
| `SET t.field += expr` | Not legal — Neo4j's `+=` is **map-merge at node level** (`SET n += {prop: value}`) and is undefined at property level. | **List-append** on a single property. Initializes to `[expr]` when the field is absent. The RHS is appended as a single element even if it is itself a list (`SET t.tags += t.extras` → nested). For Neo4j-portable list concat, use `SET t.tags = t.tags + "x"` instead — fmql's `+` follows Neo4j semantics; `+=` keeps fmql's initialize-when-absent ergonomic and the nesting-on-list-RHS behavior pinned by ADR 0008. |
| `-[:f*n]->` | Exactly `n` hops. | **One to `n` hops**, the same as `*1..n` (and `*..n`), so `*3` also returns the one- and two-hop rows, with no error. For exactly `n` hops write `*n..n`. |
| `id(n)` | Returns the engine-assigned numeric node id. | Removed in fmql. There is no engine-assigned numeric id; for stable identity, use the `_id` / `_path` pseudo-fields, which are not shadowable by frontmatter. |
| `path(...)` | The `path` type is a sequence of nodes and relationships. | Removed in fmql. To resolve a value through the path resolver, write `resolve(v, "path")` explicitly. |
| `uuid(...)` / `slug(...)` | Not Cypher built-ins today, but exist in plugin libraries and may land in standard Cypher. | Removed in fmql. Compose explicitly: `field(resolve(v, "uuid"), "uuid")`, `field(resolve(v, "slug"), "slug")`. |

The chosen direction for these divergences is captured in [`docs/decisions/0008-cypher-divergences-from-neo4j.md`](../../docs/decisions/0008-cypher-divergences-from-neo4j.md). Future divergences will be appended to this section.

##### Portability tips

For queries that should also run on Neo4j, prefer binary `+` over `+=`:

- `SET t.tags = t.tags + "x"` (fmql ↔ Neo4j) — extends a list-valued field. On a document with no `tags` it writes an empty `tags:` (null, since a missing value plus anything is null); use `+=` when the field should be initialized.
- `SET t.tags = t.tags + t.extras` (fmql ↔ Neo4j) — extends with another list. fmql's `+=` would *nest* the RHS as a single element; `+` matches Neo4j's extend semantics.
- `SET t.tags += "x"` (fmql only) — append-or-initialize. Neo4j has no equivalent at property level. Keep this when the initialize-when-absent ergonomic matters more than portability.

### Editing via update

`fmql update` is the one-stop shop for bulk edits. It requires a `SET` and/or `REMOVE` clause and rejects `RETURN`/`ORDER BY`; use `fmql query` when you want to write *and* project in the same query.

```bash
# Migrate id-shaped references to slugs.
fmql update 'MATCH (t) SET t.depends_on = field(resolve(t.depends_on, "id"), "slug")' -w ./project

# Append to a list-valued field.
fmql update 'MATCH (t) WHERE t.status = "active" SET t.tags += "urgent"' -w ./project

# Remove a field across many packets.
fmql update 'MATCH (t) WHERE t.archived = true REMOVE t.draft_notes' -w ./project

# Toggle a boolean.
fmql update 'MATCH (t) WHERE t.flagged = false SET t.flagged = NOT t.flagged' -w ./project

# Drop a single value from a list.
fmql update 'MATCH (t) SET t.tags = [x IN t.tags WHERE x <> "deprecated"]' -w ./project

# Rename a field (SET + REMOVE; the new key lands at the end of the YAML map).
fmql update 'MATCH (t) WHERE t.assignee IS NOT EMPTY
             SET t.assigned_to = t.assignee REMOVE t.assignee' -w ./project

# Filter by virtual properties in WHERE.
fmql update 'MATCH (t) WHERE t.path = "tasks/task-42.md" SET t.status = "done"' -w ./project

# SET + RETURN: write then project the updated rows (use `fmql query`).
fmql query 'MATCH (t) WHERE t.status = "old" SET t.status = "archived" RETURN t' -w ./project --yes
```

## Traversal & resolvers

`--follow FIELD` turns the result set into the starting seeds for a graph walk along that field. `--depth N` bounds the walk (use `*` for transitive). `--direction reverse` walks incoming edges instead of outgoing.

```bash
# Direct dependencies of one task
fmql query 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./project --follow blocked_by --depth 1

# Full transitive dependency chain
fmql query 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./project --follow blocked_by --depth '*'

# What does task-42 unblock? (reverse edge)
fmql query 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./project --follow blocked_by --direction reverse
```

`--follow` chains a graph walk after the Cypher result, so `RETURN` must be a single packet variable. Express native multi-hop traversal in `MATCH` itself when possible.

References in frontmatter fields are resolved by the selected resolver:

- `path` (default) — relative filesystem paths, e.g. `blocked_by: ../tasks/task-41.md`.
- `uuid` — matches a `uuid` frontmatter field on other packets (string values only).
- `slug` — matches a `slug` frontmatter field on other packets, falling back to file stem.
- `id` — matches an `id` frontmatter field; accepts both int and string values, so `depends_on: [1, 8, 17]` resolves out of the box on roadmap/ADR/ticket corpora where YAML coerces unquoted IDs to ints.
- `key` — matches the key of the folder that holds the packet, the field set for that folder by `fmql.keys` in `WORKSPACE.md` (see [Keys](#keys)). `42`, `'42'` and `'0042'` all match a key of 42.

Pass `--resolver uuid` / `--resolver slug` / `--resolver id` / `--resolver key` to switch the default for one invocation. A field bound in `WORKSPACE.md` keeps its binding in a `MATCH` relation; see [Resolver order](#resolver-order).

Resolver bindings can fall through silently — e.g. binding `uuid` to a field whose values are integers will produce empty edges with no error. `fmql subgraph` emits a `warning:` line to stderr for each unresolved-edge field unconditionally (its whole job is edge traversal — silent mismatches defeat the purpose); each warning includes an `observed as list[int] in 17 packets`-style summary so you see the smoking gun next to the symptom. For `fmql query` / `fmql update`, pass `--diagnose` (off by default for performance) to opt into the same scan; set `fmql.diagnose: true` in `WORKSPACE.md` to enable it by default for a workspace.

Reach for `fmql describe -w <workspace>` as the canonical way to inspect what fields exist and what types they hold — it's the standalone equivalent of the per-mismatch summary, and the right tool to run before configuring resolvers.

> Quote IDs with leading zeros (`id: "017"`) — YAML 1.2 parses unquoted `017` as the integer 17, and the `id` resolver does not bridge that gap. Quoted strings only match quoted strings; unquoted ints only match unquoted ints (with a string fallback for cross-coercion).

### Workspace configuration (`WORKSPACE.md`)

Drop a `WORKSPACE.md` file at the workspace root with an `fmql:` block in its frontmatter to bind resolvers per field — eliminating the need for `--resolver` on every command:

```markdown
---
fmql:
  default_resolver: path
  resolvers:
    depends_on: id
    supersedes: slug
    blocked_by: uuid
  keys:                # optional; the field that keys the documents of a folder
    spec: id
  diagnose: true       # optional; enables --diagnose by default for this workspace
  directory_link_indexes: [WORKSPACE.md, index.md, README.md]  # optional; controls [x](dir/) resolution
---

# My Workspace

Free-form notes here. The body is ignored by fmql; only the `fmql:` block in frontmatter is configuration.
```

An unknown resolver name in `WORKSPACE.md` raises an error at workspace load time. `fmql.diagnose` must be a boolean — non-bool values raise an error.

#### Resolver order

A reference field is resolved by the first of:

1. A resolver given for a walk: `--resolver` with `--follow` on `fmql query`, `--resolver` on `fmql subgraph` for its `--follow` fields, or `resolver=` in Python's `Query.follow()`.
2. The field's binding in `WORKSPACE.md` (`fmql.resolvers`). In Python, `Workspace(resolvers=…)` replaces the binding of each field it names.
3. The default resolver: `--resolver` on `fmql query` and `fmql update`, or `Workspace(default_resolver=…)` in Python; without either, `fmql.default_resolver` in `WORKSPACE.md`.
4. `path`.

So on `fmql query` and `fmql update`, `--resolver` sets the default resolver: in a `MATCH` relation, a field's binding in `WORKSPACE.md` wins over it, and `--resolver` resolves the fields with no binding. With `--follow` on `fmql query`, `--resolver` is also the resolver of the walk, so it wins over the field's binding there.

On `fmql subgraph`, `--resolver` applies only to the walk of the `--follow` fields, where it wins over the field's binding. A `MATCH` relation in its query goes by the field's binding, then `fmql.default_resolver`, then `path`, and never by `--resolver`: with no binding for `parent` and no `fmql.default_resolver`, `fmql subgraph 'MATCH (a)-[:parent]->(b) RETURN b' --follow parent --resolver slug` resolves `parent: shared` by `path`, so when only a document with `slug: shared` would match, it seeds nothing.

#### Keys

`keys` maps a folder to a field, and that field becomes the key of each document directly in that folder (not in its subfolders), like a primary key in SQL. A key is set per folder because one workspace can number several kinds of document on their own: task 30 and ADR 30 are two documents.

```markdown
---
fmql:
  keys:
    spec: id
    docs/decisions: id
  resolvers:
    depends_on: key
---
```

With this `WORKSPACE.md`:

- `[[42]]` in a document of `spec/` finds the document in `spec/` whose `id` is 42.
- `[[docs/decisions/30]]` finds the document in `docs/decisions/` whose `id` is 30, from any folder.
- `depends_on: [41, 42]` in a document of `spec/` finds each value by the key of `spec/`, through the `key` resolver.

A link tries a path first, then a file name, then the key, so a link that matches a path or a file name finds the same document it would without `keys`. The file name is looked up in the whole workspace, not only in the link's folder: with `other/5.md` present, `[[5]]` in a document of `spec/` finds `other/5.md`, not the spec whose `id` is 5. Keys that read as the same whole number match: `42`, `'42'` and `'0042'` name one document, so specs whose ids are padded and quoted work as they are. When two documents in one folder share a key, a link or a `key`-resolver value picks the first by path, and `--diagnose` warns, naming both: `warning: key 5 in spec/c.md (field 'depends_on') is ambiguous; picked spec/a.md (alternates: spec/b.md)` for a value, the usual ambiguous-wikilink warning for a link. A `keys` that is not a mapping of folders to field names, or that has two entries for one folder (`spec` and `spec/`), raises an error naming `WORKSPACE.md` when the workspace loads. The root is the folder `.`.

### Wikilinks (Obsidian compatibility)

fmql recognises Obsidian's wikilink shapes as graph edges directly — no resolver configuration required.

- **Body wikilinks.** Every `[[Note Name]]` (or `[[Note Name|alias]]`) found in a packet's markdown body becomes an edge of type `mentions` to the resolved target. The alias is ignored for resolution; the target is the substring before `|`.
- **Body embeds.** Every `![[Note Name]]` becomes an edge of type `embeds` to the resolved target (see "Embeds" below).
- **Frontmatter `[[]]` values.** A frontmatter property whose value is wholly `[[X]]` (scalar or list item) becomes an edge typed by the property name, bypassing the configured resolver. Mixed lists work: `related: ["[[Strategy]]", "playbook.md"]` produces one wikilink edge for `Strategy` and one resolver-path edge for `playbook.md`.

```bash
# Body wikilinks query as `mentions` edges
fmql query 'MATCH (a)-[:mentions]->(b) WHERE a._id = "Index.md" RETURN b' -w ./vault
fmql query 'MATCH (n) WHERE n._id = "Index.md" RETURN n' -w ./vault --follow mentions --depth '*'

# Frontmatter `[[]]` items typed by property name
fmql query 'MATCH (a)-[:related]->(b) RETURN a, b' -w ./vault
```

Resolution rules:

- `[[Note Name]]` matches a packet whose filename (without `.md`) equals `Note Name`. When two packets share a basename, fmql picks the alphabetically first packet id and emits a `--diagnose` warning listing the alternates.
- `[[folder/Note Name]]` resolves as a workspace-relative path (`.md` is appended if absent).
- When neither a path nor a file name matches, a link tries a key set by `fmql.keys` (see [Keys](#keys)): `[[42]]` the key 42 in the folder of the document that holds the link, `[[docs/decisions/30]]` the key 30 in `docs/decisions/`.
- `[[Note#heading]]` and `[[Note^block-id]]` resolve to the file; heading/block fragments are stripped (block-level edges are out of scope for v1).
- Missing target: the edge is silently dropped; pass `--diagnose` to surface a stderr warning identifying the source packet and the raw link text.

Shadowing: when a frontmatter item matches `[[X]]`, the wikilink path runs and the configured resolver is *not* called for that item. Combined with body wikilinks, this means: if your `mentions` frontmatter property has a `[[X]]` item and your body also links to the same packet, you still get one edge (per-call dedup), not two.

#### Embeds

Obsidian's `![[Note]]` syntax — "render the target's content here" — is parsed as a separate edge type, `embeds`. Resolution rules are identical to plain wikilinks (basename + alphabetical tiebreak, path form, alias / `#heading` / `^block` fragments stripped to the file).

```bash
# Body embeds query as `embeds` edges
fmql query 'MATCH (a)-[:embeds]->(b) WHERE a._id = "Embedder.md" RETURN b' -w ./vault
fmql query 'MATCH (n) WHERE n._id = "Embedder.md" RETURN n' -w ./vault --follow embeds --depth 1
```

`embeds` and `mentions` are deliberately **not unioned**. A note containing both `[[X]]` and `![[X]]` to the same target produces *two* edges of different types — one `mentions`, one `embeds` — so a consumer asking "what does this note transclude?" can distinguish that from "what does it link to". `--follow mentions` traverses mentions only, and `--follow embeds` traverses embeds only. To ask the broader "any reference" question today, run the two queries and union the results client-side.

Attachments (`![[image.png]]`) appear as dangling embeds today — fmql's workspace loads only markdown packets, so the target doesn't resolve. Pass `--diagnose` to surface the offending occurrence (the warning uses `embed ![[X]]` so you can grep the source). If attachment indexing lands as a separate workstream, attachment embeds will pick up resolution for free through the same `workspace.packets` lookup.

Frontmatter `![[X]]` is **not** parsed. Frontmatter values don't render in Obsidian, so the embed prefix is meaningless there — `![[X]]` in a frontmatter scalar stays an opaque string and goes through the resolver (or no resolver) like any other value.

#### Markdown inline links

CommonMark inline links — `[label](path.md)` — are recognised alongside wikilinks. Many vaults mix the two syntaxes (anything imported from Logseq, plain-markdown notes, or exported docs uses inline links exclusively); fmql treats them as the same kind of reference.

- **Body inline links.** Every `[label](Note.md)` becomes a `mentions` edge to the resolved target — *the same field as body wikilinks*. The two body syntaxes union with per-call dedup: a body containing both `[[X]]` and `[x](X.md)` to the same target produces *one* `mentions` edge, not two. Pointing at different targets produces two distinct edges. See [ADR 0014](../../docs/decisions/0014-markdown-inline-links-fuse-with-wikilinks-under-mentions.md) for the union rationale (and the contrast with embeds, which deliberately don't fuse).
- **Frontmatter whole-value inline links.** A property whose value is wholly `[label](path)` (scalar or list item) becomes an edge typed by the property name, bypassing the configured resolver — symmetric with the `[[X]]` whole-value rule. Mixed lists work: `related: ["[[Strategy]]", "[playbook](Playbook.md)", "extra.md"]` produces three edges (wikilink, markdown link, resolver-path).

```bash
# Body markdown inline links join `mentions` alongside wikilinks
fmql query 'MATCH (a)-[:mentions]->(b) WHERE a._id = "Index.md" RETURN b' -w ./vault
fmql query 'MATCH (n) WHERE n._id = "Index.md" RETURN n' -w ./vault --follow mentions --depth 1

# Frontmatter `[label](path)` items typed by property name
fmql query 'MATCH (a)-[:canonical]->(b) RETURN a, b' -w ./vault
```

Parse-time exclusions (no edge, no diagnostic noise):

- **External URLs**: target contains `://` (any scheme — `http`, `https`, `ftp`, etc.). `[anthropic](https://anthropic.com)` produces no edge.
- **Anchor-only**: target reduces to empty after stripping `#…` / `?…`. `[top](#heading)` produces no edge.
- **Image syntax**: `![label](image.png)` — a leading `!` flips this to image embedding, which is out of scope.

Resolution rules ([ADR 0015](../../docs/decisions/0015-source-relative-markdown-link-resolution.md)):

- **Source-relative by default.** `[label](path)` resolves relative to the directory of the file containing the link — same convention as GitHub, mkdocs, Obsidian, and every CommonMark renderer. `[r](agents/researcher.md)` in `business/competition/WORKSPACE.md` resolves to `business/competition/agents/researcher.md`.
- **`..` walks up.** `[s](../../notes/strategy.md)` from `business/competition/reports/openai.md` resolves to `business/notes/strategy.md`. A walk that pops past the workspace root is dangling.
- **Leading `/` is workspace-root anchored.** `[t](/TopLevel.md)` from any source resolves to `TopLevel.md` at the workspace root.
- **No basename-stem fallback.** Markdown link syntax is unambiguously path-form; there's no `[[Strategy]]`-style "find any packet whose basename is Strategy." A missing path is just dangling.
- `.md` is appended only when the last path segment has no extension: `[s](Note)` resolves to `Note.md` (from the source dir), but `[s](photo.png)` and `[s](script.py)` keep their extensions and dangle (fmql indexes `.md` only).
- `[s](Note.md#section)` and `[s](Note.md?x=1)` strip the fragment/query and resolve to the file.
- Percent-encoded paths are decoded via `urllib.parse.unquote` before lookup: `[note](My%20Note.md)` resolves to `My Note.md`. (Wikilinks aren't percent-decoded — Obsidian doesn't encode them.)
- Missing target: the edge is silently dropped; pass `--diagnose` to surface a stderr warning identifying the source packet and the raw link text.

Parser scope (first iteration): balanced `[...]` and `(...)` only — no nested brackets, no angle-bracket URLs (`[s](<path with spaces>)`), no reference-style links (`[s][ref]` + `[ref]: path`), no autolinks (`<https://…>`). Real vaults rarely hit these; extend in a follow-up if one does.

##### Directory links

A trailing slash on the target — `[gtm](../gtm/)`, `[t](/docs/)`,
`[mkdocs-style](docs/foo/)` — signals "point at the section inside this
directory, not a specific file." Resolution probes a workspace-wide ordered
list of index filenames (`fmql.directory_link_indexes`) inside the resolved
directory and returns the first match. Default order is `WORKSPACE.md` →
`index.md` → `README.md`: fmql's own section convention first, then mkdocs /
GitHub conventions to cover imported vaults without rewriting links.

```markdown
---
fmql:
  directory_link_indexes: [WORKSPACE.md, index.md, README.md]
---
```

Composes with the rest of the resolution rules:

- Source-relative: `[gtm](../gtm/)` from `business/competition/reports/foo.md`
  resolves to `business/gtm/WORKSPACE.md`.
- Leading `/`: `[t](/docs/)` resolves to `docs/WORKSPACE.md` (or whichever
  index file matches first) from any source.
- Walks above the workspace root: same dangling outcome as any other
  above-root link.

If no configured name matches a file inside the directory, the link dangles
with the `directory_no_index` warning, which names the directory and the index
filenames tried (see [Diagnostic kinds](#diagnostic-kinds)). Add a file with one of the
configured names or extend `directory_link_indexes` to pick up another
convention. Specifying `directory_link_indexes: [index.md]` flips the
precedence and ignores `WORKSPACE.md` entirely. See
[ADR 0016](../../docs/decisions/0016-directory-links-resolve-via-index-list.md)
for the design rationale.

##### Diagnostic kinds

When `--diagnose` (or `fmql.diagnose: true`) is on, unresolved markdown-link
warnings are kind-specific so you can triage at a glance:

- **`unresolved`** — generic miss; the path just doesn't exist.

      warning: link [...](Missing.md) in notes/inbox.md (field 'mentions') matches no packet

- **`above_root`** — source-relative `..` walks pop past the workspace top.
  The target may exist on disk, but outside the indexed corpus.

      warning: link [...](../../../external.md) in notes/deep/file.md (field 'mentions') walks above workspace root — target is outside the indexed corpus

- **`outside_workspace`** — absolute path to a location outside the
  workspace (e.g. `/Users/...`, `/home/...`, `/tmp/...`).

      warning: link [...](/Users/me/notes.md) in vault/index.md (field 'mentions') points outside workspace — absolute paths to external locations don't resolve

- **`missing_leading_slash`** — source-relative resolution failed, but a
  workspace-rooted lookup of the same path would have succeeded. The
  warning carries the exact `/path` to use as a fix-hint.

      warning: link [...](competition/reports/foo.md) in business/landscape.md (field 'mentions') matches no packet — did you mean [...](/competition/reports/foo.md)? (leading slash anchors at workspace root)

- **`directory_no_index`** — trailing-slash directory link where the
  resolver couldn't find any of the configured index files. The warning
  names the resolved directory and lists the filenames probed so the
  author can either rename a file inside the directory or extend
  `directory_link_indexes` in `WORKSPACE.md`.

      warning: link [...](../../gtm/) in business/competition/reports/foo.md (field 'mentions') resolves to directory 'business/gtm' but no index file found (tried: WORKSPACE.md, index.md, README.md)

The classification is a diagnostic-layer enrichment — resolution stays
single-pass on the hot path. See
[ADR 0017](../../docs/decisions/0017-markdown-link-diagnostics-are-kind-specific.md)
for the design rationale.

For the whole reachability closure as structured graph data (not a row set), use `fmql subgraph`. It emits `{nodes, edges}` JSON by default (`--format raw`), or a Cytoscape.js-ready shape with `--format cytoscape`:

```bash
# Default: {nodes, edges} for jq / custom pipelines
fmql subgraph 'MATCH (t) WHERE t.status = "active" RETURN t' -w ./project --follow blocked_by

# Cytoscape.js: {elements: {nodes, edges}} with data wrappers + synthesized edge IDs,
# ready for cy.add(…) or cytoscape({elements: …})
fmql subgraph 'MATCH (t) WHERE t.status = "active" RETURN t' -w ./project --follow blocked_by --format cytoscape > graph.json
```

## Aggregation & describe

Group-and-aggregate returns one row per group:

```python
from fmql import Query, Workspace
from fmql import Count, Sum, Avg

ws = Workspace("./project")
(
    Query(ws)
    .where(type="task", in_sprint="sprint-3")
    .group_by("status")
    .aggregate(count=Count(), points=Sum("points"))
)
```

`describe` is the canonical way to introspect what's in a workspace — fields observed, types seen per field, and a sample of distinct values. Run it before configuring resolvers, before authoring a Cypher query against an unfamiliar corpus, or whenever an edge field surprises you with empty results. `fmql subgraph` already inlines a focused version of this summary on resolver mismatch (see [Traversal & resolvers](#traversal--resolvers)); `fmql describe` is the standalone workspace-wide view.

```bash
fmql describe -w ./project
fmql describe -w ./project --format json --top 10
```

## Editing & safety

All edits go through `fmql update` (or `fmql query` if you also need `RETURN`). Every edit is previewable, confirmable, and preserves comments, key order, quoting, and body bytes. See [Editing via update](#editing-via-update) for the operator reference and recipe library.

```bash
# Bulk migration with diff + confirm prompt
fmql update 'MATCH (t) WHERE t.status != "done" AND t.due_date < today+0d SET t.status = "escalated"' -w ./project

# Preview without writing
fmql update 'MATCH (t) SET t.status = "done"' -w ./project --dry-run

# Skip the confirm prompt
fmql update 'MATCH (t) WHERE t.flagged = false SET t.flagged = true' -w ./project --yes
```

Python equivalent:

```python
from fmql import Workspace, Query

ws = Workspace("./project")
plan = Query(ws).where(status="active").set(status="reviewed")
print(plan.dry_run())       # unified diff
plan.apply(confirm=False)   # write
```

**Safety model.** Bulk edits print a unified diff and prompt before writing. `--dry-run` shows the diff without writing; `--yes` skips the prompt. The prompt reopens `/dev/tty` so it survives output redirection — on systems without a tty (CI, containers), pass `--yes`.

**Formatting.** fmql re-emits edited YAML with a mapping indent of 2, a sequence indent of 4 and a dash offset of 2 (ruamel.yaml's `indent(mapping=2, sequence=4, offset=2)`), so a list item is written as `  - item`. Files that don't conform can still be parsed; only edited files are re-emitted, and untouched keys round-trip byte-for-byte, numbers and timestamps written as they were read (`+12`, `-.Inf`, `2024-01-01t10:00:00.5`), except for a few spellings ruamel.yaml writes its own way ([ADR 0035](../../docs/decisions/0035-hand-written-values-keep-their-text-on-write.md)): a null is written empty (`a: ~` becomes `a:`, a list item `-` becomes `- `), a boolean in lowercase (`True` becomes `true`), single-quoted text with a tab double-quoted (`'a<tab>b'` becomes `"a\tb"`), an escape in double-quoted text as its character (`"\u00e9"` becomes `"é"`), and a list or mapping in a list item starting on the dash's line (`-` then `  b: 1` becomes `- b: 1`).

### Fast reads and writes

Reading and writing both take `fast`, off by default.

- **Without `fast`** a read gives ruamel.yaml's round-trip objects, and a write keeps the formatting they hold, as described above.
- **With `fast`** (`--fast` on the CLI, `fast=True` in Python) frontmatter is read with PyYAML on libyaml's C parser into plain Python values (`dict`, `list`, `str`, `int`, ...), and written with its C emitter. It is several times quicker on large workspaces and the values are the same, but a fast read keeps no formatting and a fast write keeps none either: comments are dropped, quoting is only what the values need, lists are in block style, and indentation is PyYAML's.

Nothing matches plain values back to a file's original formatting. A file read with `fast=True` and written without it is written by the round-trip writer as plain YAML, with the same loss of comments and quoting; to keep a file's formatting, read and write it without `fast`. On the CLI one `--fast` flag sets both.

```bash
fmql update 'MATCH (t) SET t.reviewed = true' -w ./project --yes --fast
```

```python
ws = Workspace("./project", fast=True)   # plain values
plan = Query(ws).where(status="active").set(status="reviewed")
print(plan.dry_run(fast=True))           # the diff a fast write makes
plan.apply(confirm=False, fast=True)
```

Reads that take `fast`: `Workspace`, `parse`, `parse_file`, `from_yaml` and `deserialize_to_markdown`. Writes that take it: every `EditPlan` method that renders or writes (`compile`, `preview`, `preview_diff`, `dry_run`, `summary`, `has_changes`, `apply`), `fmql.serialize` / `Packet.serialize` and `deserialize_to_markdown`. After `apply`, written files are read again the way their workspace reads. A fast write that leaves a file's values unchanged leaves the file untouched.

Both paths read YAML 1.2 exactly as ruamel.yaml does: `yes`/`on` stay strings, `0023` is the integer 23, `1e3` is a float. Frontmatter libyaml cannot read the same way (explicit `!tags`, `<<` merge keys, duplicate keys, input libyaml rejects) is read by ruamel.yaml and then made plain, so its values never differ; a value with an explicit tag (`!custom v`) has no plain form and stays a ruamel object. If PyYAML was built without libyaml, `fast` reads and writes take that same ruamel.yaml route, still giving and writing plain values.

### Invalid numbers and dates

A plain value shaped like a number or date that is not a valid one, such as `2024-13-45` or `2024-02-30 10:00:00`, is read as the text it was written as, with a warning naming the file and the value:

```
UserWarning: notes/a.md: '2024-13-45' is not a valid number or date; read as text
```

The file is not skipped. Read and written without `fast`, the value is left exactly as written. Read or written with `fast`, it is plain text and gets quotes (`'2024-13-45'`), which read back as the same text.

With `--strict` (CLI) or `strict=True` (Python: `Workspace`, `parse`, `parse_file`, `from_yaml`, `deserialize_to_markdown`) such a value is an error instead: a workspace scan skips the file with a warning saying why, and a single-document command fails. A value tagged explicitly but not valid (`!!int abc`) is always an error.

## Document JSON / YAML I/O

`fmql serialize` and `fmql deserialize` round-trip a single markdown-with-frontmatter document through a canonical `{header, body}` shape — useful for piping into other tools, generating documents programmatically, or embedding fmql output in a larger data pipeline.

```bash
fmql serialize notes/today.md --format json
```

```json
{
  "header": { "title": "Today", "tags": ["inbox"] },
  "body": "# Today\n\nSome notes...\n"
}
```

`--format yaml` emits the same shape as YAML (with the body as a `|` block scalar). `deserialize` reads the structured form on stdin and writes markdown to stdout:

```bash
cat doc.json | fmql deserialize --format json > notes/today.md
```

`deserialize --fast` reads and writes the header on the fast path, and `serialize --fast` reads the file on it (see [Fast reads and writes](#fast-reads-and-writes)).

`header` semantics on `deserialize`:

| Input                    | Resulting markdown                          |
|--------------------------|---------------------------------------------|
| `header` absent / `null` | No fence pair — emits raw markdown body     |
| `header: {}` (empty map) | Empty fence pair `---\n---\n`               |
| `header: { ... }`        | Fence pair with serialized YAML             |

Round-trip fidelity:

- **YAML round-trip** is byte-identical for canonical inputs (LF endings, no BOM, simple scalars, dates, lists, nested maps).
- **JSON round-trip** preserves frontmatter keys, ordering, and body content. JSON has no native date type, so `due: 2026-04-10` survives as the ISO string `"2026-04-10"` and re-emits as a quoted YAML string on `deserialize` rather than a bare YAML date.
- **Line endings, BOM and the final newline.** JSON keeps the body's bytes, CRLF line endings included, but writes the fence and frontmatter lines with LF, so a CRLF document comes back with mixed endings (`---\na: 1\n---\nx\r\ny\r\n`). YAML writes the body as a `|` block, which turns CRLF into LF. Both keep a missing final newline, and both drop a BOM. If you need byte-exact round-trip, use the Python `parse → serialize` API on the file directly (see [Use fmql as a frontmatter parser](#use-fmql-as-a-frontmatter-parser)).

## Writing a search backend

Third-party packages can register search backends via the `fmql.search_index` entry-point group. Core makes no assumptions about what an index is or where it lives — the backend decides.

Pick one of two protocols:

- `ScanSearch` — scans the workspace at query time. No build step.
- `IndexedSearch` — builds a persistent index that `fmql index` rebuilds and `fmql search --index LOCATION` queries.

Minimal scan backend:

```python
from fmql.search import BackendInfo, ScanSearch, SearchHit

class MyBackend:
    name = "mine"

    def query(self, text, workspace, *, k=10, options=None):
        hits = []
        for pid, packet in workspace.packets.items():
            if text.lower() in packet.body.lower():
                hits.append(SearchHit(packet_id=pid, score=1.0))
                if len(hits) >= k:
                    break
        return hits

    def info(self):
        return BackendInfo(name=self.name, version="0.1.0", kind="scan")
```

Register in your `pyproject.toml`:

```toml
[project.entry-points."fmql.search_index"]
mine = "my_package:MyBackend"
```

After `pip install`, `fmql list-backends` will pick it up and `fmql search "text" --backend mine --workspace ./ws` will invoke it. For indexed backends, also implement `parse_location`, `default_location`, and `build`; `fmql.search.conformance` exposes reusable assertions you can drive from your own tests.

## Development

```bash
uv sync --group dev
make test                         # run pytest
make lint                         # ruff + black --check
make cov                          # pytest with coverage (fails under 84%)
make format                       # black
make test-live                    # opt-in semantic live tests against a real embedding model;
                                  # what they need: docs/fmql-semantic.md (Live tests)
make release-check PKG=<package>  # check that fmql or fmql-semantic is ready to release;
                                  # the release flow it is part of: docs/monorepo.md (Release flow)
```

The property tests (`tests/test_properties.py`, Hypothesis) try the same inputs on every run. To search further, on new inputs each run: `uv run pytest tests/test_properties.py --hypothesis-profile=fmql-wide`.