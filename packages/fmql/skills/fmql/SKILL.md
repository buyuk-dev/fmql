---
name: fmql
description: Query, traverse and bulk-edit the YAML frontmatter of a folder of markdown files with the fmql CLI. Use it when the user works with a directory of .md files (notes, tasks, an Obsidian vault, a knowledge base) and asks about frontmatter fields such as status, priority, tags, dates or links between files, as in "find all tasks where…", "set status on every overdue task", "what is blocking task-42", "find dependency cycles", "describe this workspace" or "bulk-edit frontmatter". It also covers semantic search with the fmql-semantic plugin, for finding notes by meaning or topic, hybrid BM25 and embedding search, reranking and indexing a vault, as in "find my notes about quarterly planning" or "semantic search my vault".
---

# fmql

fmql queries and edits a folder of markdown files with YAML frontmatter as if it were a database. Each file is a *packet*, and its id is its path relative to the workspace root. There is no schema and no setup. Install it with `pip install fmql`.

## When to use fmql

Use fmql rather than grep or a script when:

- a filter compares frontmatter values, such as `t.priority > 2` or `t.due_date < today+0d`. grep only matches text.
- the same field must change in many files. fmql keeps comments and key order, which sed and most scripts do not.
- the question follows links between files, such as `blocked_by` or `belongs_to`, over one hop, many hops or around a cycle.
- you need to learn which fields an unknown workspace holds.
- the user wants files about a topic rather than files with given words: see [Semantic search](#semantic-search).

Use grep when you want a literal string in the body and the frontmatter does not matter.

## Start here

On a workspace you do not know, run `fmql describe` first. It lists every field, the types its values take and its most common values. Field names you guess give empty results that look like a bug.

```bash
fmql describe -w ./proj
fmql describe -w ./proj --format json --top 10
```

This skill holds only what `--help` does not say. For flags and output formats, run `fmql --help` and `fmql <command> --help`, and read them before you use a command for the first time. To parse output, ask for `--format json`.

## Query

`fmql query` takes one Cypher query. Put it in single quotes, so the shell leaves it alone.

```bash
fmql query 'MATCH (t) WHERE t.status = "active" AND t.priority > 2 RETURN t' -w ./proj
fmql query 'MATCH (t) WHERE t.status IN ["todo", "doing"] AND t.due_date < today+0d RETURN t.title, t.due_date ORDER BY t.due_date' -w ./proj
fmql query 'MATCH (t) WHERE t.tags CONTAINS "urgent" RETURN count(t)' -w ./proj
fmql query 'MATCH (t) WHERE t.title MATCHES "^\\[WIP\\]" RETURN t' -w ./proj
```

What fmql's Cypher does that you might not expect:

- **Comparisons never convert types.** `t.priority > 2` matches only numbers. A file with `priority: high` or `priority: "3"` is left out of the result, without an error. When results seem to be missing, check the field's types with `fmql describe`.
- **Dates.** Compare dates only with relative dates, and the offset is required. `today`, `yesterday` or `tomorrow` with a `d` or `w` offset, such as `today+0d` or `today-2w`, gives a date. `now`, or an `s`, `m` or `h` offset, gives a date and time. A date field, such as `due: 2026-12-01`, needs the first kind: `t.due < today+1h` returns nothing, without an error. A field with a time needs the second kind, and only when the time has a timezone (`Z` or an offset such as `+01:00`): a time with no timezone, such as `2026-12-01T10:00:00`, matches no relative date, silently, so check the field's values with `fmql describe` or a query before you rely on a date comparison. `today()` and a bare date such as `2026-05-01` do not parse, and a quoted date is a string, which never matches a date value.
- **Labels are ignored.** `MATCH (t:Task)` matches every file, so an update on it edits the whole workspace. Filter on a field instead: `MATCH (t) WHERE t.type = "task"`.
- **`count(t)` must be the only RETURN item.** `RETURN t.status, count(t)` fails. For counts per value, use `group_by` in [Python](#python).
- **Missing and empty.** `IS NULL` matches a field that is missing or null. `IS EMPTY` matches one that is missing, null or empty (`""`, `[]` or `{}`). `IS NOT NULL` and `IS NOT EMPTY` match the rest.
- **`<>` and `NOT IN` match files that lack the field.** `t.status <> "done"` also returns files with no `status`, so an update on it edits them too. Add `AND t.status IS NOT NULL` to leave them out.
- `CONTAINS` finds a substring in a string, or an element in a list. `MATCHES` tests a regular expression. Inside a Cypher string, write a backslash twice.
- `t.path`, `t.filename` and `t.slug` come from the file's path, unless the frontmatter has a field of that name.
- **`t.id` reads the frontmatter `id` field**, which is empty for a file without one. `t._id` and `t._path` always give the path, so use them to name a file.

## Follow links

A link is a frontmatter value that names another file. A resolver finds that file:

| Resolver | The value is |
|---|---|
| `path` (the default) | a path, relative to the file that holds it |
| `uuid` | the target's `uuid` field |
| `slug` | the target's `slug` field, or its file name without `.md` |
| `id` | the target's `id` field, as a number or a string |
| `key` | the target's key in the same folder: the field that `keys` in `WORKSPACE.md` sets for the folder, such as `keys: {spec: id}` |

Set them in the `fmql:` block of the workspace's `WORKSPACE.md`, under `default_resolver` and `resolvers` (one per field), or pass one with `--resolver`. A field is resolved by the first of: a resolver for a walk (`--resolver` with `--follow` on `query`, or on `subgraph` for its `--follow` fields), the field's binding in `resolvers`, the default resolver (`--resolver` on `query` and `update`, else `default_resolver`), then `path`. So in a `MATCH` relation a field's binding wins over `--resolver`, and on `subgraph` a `MATCH` relation never uses `--resolver`.

A wikilink that matches no path and no file name tries a key: `[[42]]` finds the document with key 42 in its own folder, `[[docs/decisions/30]]` the one with key 30 in `docs/decisions/`. `42`, `'42'` and `'0042'` are one key.

There are two ways to follow links:

- `--follow FIELD` walks from the files a query returns. `--depth` sets the number of hops (`'*'` for all of them), `--direction reverse` walks the links that point at those files, and `--include-origin` keeps the files you started from. `fmql subgraph` returns the files and links it reaches as JSON.
- A MATCH pattern names the hops inside the query, and can filter the files at both ends. `*` follows any number of hops, `*1..3` from one to three.

```bash
fmql query 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./proj --follow blocked_by --depth '*' --resolver uuid
fmql query 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./proj --follow blocked_by --direction reverse --resolver uuid
fmql subgraph 'MATCH (t) WHERE t.uuid = "task-42" RETURN t' -w ./proj --follow blocked_by --resolver uuid
fmql query 'MATCH (a)-[:belongs_to]->(e) WHERE e.type = "epic" AND a.status <> "done" RETURN a, e' -w ./proj
fmql query 'MATCH (a)-[:blocked_by*1..3]->(b) WHERE b.status <> "done" RETURN a, b' -w ./proj
fmql query 'MATCH (a)-[:blocked_by*]->(a) RETURN a' -w ./proj
```

The last query finds dependency cycles. Links in a file's body count too: a `[[wikilink]]` or markdown link becomes a `mentions` link, and `![[embed]]` an `embeds` link, as in `MATCH (a)-[:mentions]->(b)`. A link that finds no file is dropped without a word. `--diagnose` reports them on stderr: one summary per link field, with a sample of the values that find no file and the resolver that would fit them, one line per wikilink or markdown link that finds no file or more than one, and one line per `key` value that finds more than one.

## Edit

`fmql update` changes the files a MATCH selects. It needs `SET` or `REMOVE`, and takes no `RETURN`.

Preview every edit with `--dry-run`, read the diff, then apply the same command with `--yes`:

```bash
fmql update 'MATCH (t) WHERE t.due_date < today+0d AND t.status <> "done" SET t.status = "overdue"' -w ./proj --dry-run
fmql update 'MATCH (t) WHERE t.due_date < today+0d AND t.status <> "done" SET t.status = "overdue"' -w ./proj --yes
```

Without `--yes`, fmql asks for confirmation on the terminal. Without `--yes` and without a terminal, as in most agent shells, the edit stops with the error `no terminal for confirmation; use --yes` and writes nothing.

More edits:

```bash
fmql update 'MATCH (t) WHERE t.status = "todo" SET t.status = "doing", t.priority = 2' -w ./proj --dry-run
fmql update 'MATCH (t) WHERE t.priority > 3 SET t.tags += "urgent"' -w ./proj --dry-run
fmql update 'MATCH (t) WHERE t.tags CONTAINS "old" SET t.tags = [x IN t.tags WHERE x <> "old"]' -w ./proj --dry-run
fmql update 'MATCH (t) WHERE t.assignee IS NOT NULL SET t.owner = t.assignee REMOVE t.assignee' -w ./proj --dry-run
fmql update 'MATCH (t) WHERE t.archived IS NOT NULL SET t.archived = NOT t.archived' -w ./proj --dry-run
```

- `+=` appends to a list, and makes the list if the field is missing. A list value is appended as one nested element: `t.tags += ["p", "q"]` on `[a]` gives `[a, [p, q]]`. Append one value per `+=`, or `SET` the whole list.
- `NOT` flips a boolean, or each element of a list of booleans. If any file it matches lacks the field or holds another type, the whole edit fails, so filter on the field first.
- A rename is a `SET` and a `REMOVE`. The new key goes at the end of the frontmatter.
- An edit keeps the frontmatter's comments and key order, and leaves the body alone. `--fast` is quicker, but rewrites the frontmatter without its comments and layout.
- A `-` after the query limits the MATCH to the packet ids read from stdin, one per line, as `fmql query` and `fmql search` print them. `fmql search` keeps only 10 hits unless `-k` says more, so the pipe below edits at most 10 files:

```bash
fmql search "auth rewrite" -w ./proj --format paths | fmql update 'MATCH (t) SET t.reviewed = false' - -w ./proj --dry-run
```

## Search

`fmql search` runs a search backend over the workspace. The default backend, `grep`, matches a literal string, and ignores case. Its `--option` keys are `case_sensitive=true` and `regex=true`. `fmql query --search` keeps only the query's results that the search finds:

```bash
fmql search "auth rewrite" -w ./proj
fmql query 'MATCH (t) WHERE t.status = "doing" RETURN t' -w ./proj --search "auth rewrite"
```

`fmql query -` reads packet ids from stdin in place of a query, so `fmql search ... --format paths | fmql query - --format json` prints the frontmatter of each hit. `fmql list-backends` lists the backends that are installed.

## Semantic search

When the user wants files by meaning or topic, or the words they use may not be in the files, read [references/semantic.md](references/semantic.md). Check first with `fmql list-backends` that the `semantic` backend is installed. If it is not, install the `fmql-semantic` package into the environment that runs fmql.

## Other things to know

- A file whose frontmatter does not parse is skipped, with the warning `skipped <path>: invalid YAML frontmatter` on stderr. If `fmql describe` counts fewer files than you expect, look for these warnings.
- A value shaped like a number or a date that is not a valid one, such as `2024-13-45`, is read as text, with a warning. `--strict` skips its file instead.
- A packet's id is its path, whatever `id` field its frontmatter has.

## Python

```python
from fmql import Query, Workspace

ws = Workspace("./proj")
for packet in Query(ws).where(status="active", priority__gt=2):
    print(packet.id, packet.frontmatter)
```

`where` takes `field__op=value`, with the ops `eq`, `ne`, `not` (an alias of `ne`), `gt`, `gte`, `lt`, `lte`, `in`, `not_in`, `contains`, `icontains`, `startswith`, `endswith`, `matches`, `exists`, `not_empty`, `is_null` and `type`. `is_null` matches only an explicit null, unlike Cypher's `IS NULL`. `.set(...)` returns a plan that writes nothing: `.preview()` shows its diff, and `.apply(confirm=False)` writes it without asking.

`Query(ws).cypher("...")` takes only a query whose RETURN is a single variable, such as `RETURN t`, and gives a `Query` to go on with. For other RETURNs, `fmql.compile_cypher(text, ws)` gives the rows.

Counts and sums per value, which Cypher cannot do, come from `group_by` and `aggregate`, with `Count`, `Sum`, `Avg`, `Min` and `Max`:

```python
from fmql import Count, Sum

Query(ws).where(type="task").group_by("status").aggregate(n=Count(), points=Sum("points"))
# {'done': {'n': 1, 'points': 2}, 'todo': {'n': 1, 'points': 3}}
```
