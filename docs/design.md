# FrontMatter Utilities (fmql)

**A schemaless query engine and editor for directories of frontmatter files.**

Point it at any directory of markdown/YAML files. Query with filters, traversal, aggregation, and graph patterns. Edit properties across single files or entire result sets. No configuration, no schema, no setup.

---

## The Problem

Frontmatter files (markdown + YAML metadata) are everywhere — project management, knowledge bases, documentation, static sites, personal notes. But working with them across a directory is limited to `grep` for reading and manual editing for writing. There's no tool that treats a directory of frontmatter files as a queryable, editable database with relationships, aggregation, and graph traversal.

Existing tools are per-ecosystem (Obsidian, Hugo, Logseq) and weak on both querying and bulk operations. Nothing lets you say "find all tasks blocked by something tagged critical, transitively" — let alone "set the status of all overdue tasks to 'escalated'."

## The Idea

A Python package + CLI that treats a directory of frontmatter files the way MongoDB treats a collection of documents — schemaless, type-aware, queryable, and editable.

**Core design decisions:**

- **Truly schemaless.** No schema files, no declarations, no configuration. The engine respects the types YAML already provides (int, float, string, bool, datetime, list, map). No additional inference or coercion. Heterogeneous data is handled honestly — a query like `priority > 2` matches files where `priority` is an integer greater than 2, and simply excludes files where it's a string or missing.

- **Relationships derived from query operators.** YAML doesn't have a "reference" type, so the engine doesn't pretend it does. When a user calls `follow("blocked_by")`, the engine resolves the values in that field as references (paths, UUIDs, slugs) and traverses. The query operation defines what a relationship is, not a schema.

- **Cypher-compatible query language.** Patterns, predicates, traversal, aggregation, and bulk edits all share one grammar — a Cypher subset. There's no separate "filter DSL" sitting alongside it; `MATCH (t) WHERE t.x = "y" RETURN t` is the canonical filter form, and `MATCH (a)-[:f*]->(b)` extends naturally into multi-hop graph patterns and cycle detection.

- **Pluggable search backends.** A backend is either a scan backend, which reads the workspace at query time and needs no build step, or an indexed backend, which builds a persistent index (`fmql index`) and answers queries from it. fmql finds backends through the `fmql.search_index` entry points, so installing a package is the only registration step. fmql ships one backend, `grep`, a text scan and the default; semantic search is the separate `fmql-semantic` package. Keeps search dependencies out of the core.

- **Edit operations on files.** Set, remove, rename, and append to frontmatter properties — on individual files or across query result sets. Edits are surgical: they modify only the YAML frontmatter block, preserving the body content, formatting, and comments. Query results pipe directly into edit operations, enabling bulk mutations like "set status to 'escalated' on all overdue tasks."

## Query Examples

```python
from fmql import Workspace, Query

ws = Workspace("./project")
q = Query(ws)

# filter by properties (types come from YAML)
q.where(status="active", priority__gt=2)

# follow a relationship
q.where(uuid="abc-123").follow("blocked_by")

# transitive traversal
q.where(uuid="abc-123").follow("blocked_by", depth="*")

# reverse: what does this task unblock?
q.where(uuid="abc-123").follow("blocked_by", direction="reverse")

# aggregation
q.where(type="task", in_sprint="sprint-3").group_by("status").count()

# combine with search (default backend: grep, a text scan;
# index="semantic" once fmql-semantic is installed and its index built)
q.where(type="task").search("indemnification clauses")

# graph pattern (Cypher subset) for the rare complex case
q.cypher("MATCH (a)-[:blocked_by*]->(a) RETURN a")  # cycle detection
```

CLI:

```bash
fmql query 'MATCH (t) WHERE t.status = "active" AND t.priority > 2 RETURN t' -w ./project
fmql query 'MATCH (t) WHERE t.type = "task" RETURN t' --follow blocked_by --depth 3 -w ./project
fmql describe -w ./project   # show observed fields, types, inconsistencies
```

## Edit Examples

Single-file operations — parse the file, edit its frontmatter, write it back (from the shell, run `fmql update` on the file's path, as in the CLI examples below):

```python
from pathlib import Path
from fmql import parse_file, serialize

path = Path("./project/tasks/task-42.md")
packet = parse_file(path)
fm = packet.frontmatter

fm["status"] = "escalated"                # set a property
fm.update(priority=1, points=5)           # set multiple
del fm["temp_notes"]                      # remove a property
fm["assigned_to"] = fm.pop("assignee")    # rename a property
fm["tags"].append("urgent")               # append to a list
fm["flagged"] = not fm["flagged"]         # toggle a boolean

path.write_text(serialize(packet), encoding="utf-8", newline="")
```

A `Workspace` reads its files when it is created, so call `ws.rescan()` after writing a file this way; otherwise a later edit through `q` works from the old values and undoes this one.

Bulk operations — query results pipe into edits. `.set()`, `.append()` and `.remove()` (like `.rename()` and `.toggle()`) return an `EditPlan`, which writes nothing until it is applied. `plan.preview()` shows the diff; `plan.apply()` writes the files. `apply()` asks for confirmation on the terminal; `confirm=False` skips the prompt.

```python
from fmql import today

# escalate all overdue open tasks
plan = q.where(status__not_in=["done"], due_date__lt=today()).set(status="escalated")
print(plan.preview())      # nothing written yet
plan.apply(confirm=False)

# tag everything in a dependency chain
q.where(uuid="task-42").follow("blocked_by", depth="*").append(tags="blocked-chain").apply(confirm=False)

# remove a deprecated field from all files
q.all().remove("old_field").apply(confirm=False)

# move a sprint's tasks to the next sprint
q.where(in_sprint="sprint-3", status__not="done").set(in_sprint="sprint-4").apply(confirm=False)
```

CLI (every edit goes through `fmql update` with a Cypher pattern):

```bash
# pinpoint one packet
fmql update 'MATCH (t) WHERE t.path = "tasks/task-42.md" SET t.status = "escalated", t.priority = 1' -w ./project
fmql update 'MATCH (t) WHERE t.path = "tasks/task-42.md" REMOVE t.temp_notes' -w ./project
fmql update 'MATCH (t) WHERE t.path = "tasks/task-42.md" SET t.assigned_to = t.assignee REMOVE t.assignee' -w ./project

# bulk
fmql update 'MATCH (t) WHERE t.status != "done" AND t.due_date < today+0d SET t.status = "escalated"' -w ./project
fmql update 'MATCH (t) WHERE t.in_sprint = "sprint-3" SET t.tags += "migrated"' -w ./project
fmql update 'MATCH (t) REMOVE t.old_field' -w ./project
```

**Safety:** Bulk edits show a preview (files affected, changes to be made) and require confirmation before writing. `--dry-run` flag for scripting. `--yes` to skip confirmation. Git-friendly by design — run `git diff` after any edit to see exactly what changed.

## What Makes It Different

| | grep/ripgrep | Obsidian search | Datasette | **This** |
|---|---|---|---|---|
| Works on any frontmatter dir | ✓ | ✗ (vault only) | ✗ (needs DB) | ✓ |
| Typed comparisons (dates, numbers) | ✗ | partial | ✓ | ✓ |
| Relationships / traversal | ✗ | ✗ | manual joins | ✓ |
| Graph patterns | ✗ | ✗ | ✗ | ✓ |
| Aggregation | ✗ | ✗ | ✓ | ✓ |
| Edit / bulk mutations | ✗ | ✗ | ✗ | ✓ |
| Pluggable search (semantic, etc.) | ✗ | ✗ | ✗ | ✓ |
| Zero setup | ✓ | ✗ | ✗ | ✓ |

## Concrete Use Case: Project Management

A JIRA-like system built on frontmatter files. Tasks, epics, sprints — each a markdown file with YAML metadata. Relationships via fields like `blocked_by`, `belongs_to`, `assigned_to`.

Queries that matter daily:

- My open tasks this sprint — `where(assigned_to="me", status__in=["todo", "in_progress"], in_sprint="current")`
- What's blocked — `where(blocked_by__not_empty=True).follow("blocked_by")`
- Sprint progress — `where(in_sprint="sprint-3").group_by("status").aggregate(count=Count(), points=Sum("points"))`
- Dependency chain — `where(uuid="task-42").follow("blocked_by", depth="*")`
- What's slipping — `where(status__not_in=["done"], due_date__lt=today())`

Edits that matter daily:

- Close a task — `fmql update 'MATCH (t) WHERE t.path = "tasks/task-42.md" SET t.status = "done"' -w ./project`
- Escalate overdue — `q.where(status__not_in=["done"], due_date__lt=today()).set(status="escalated").apply(confirm=False)`
- Reassign someone's tasks — `q.where(assigned_to="bob").set(assigned_to="alice").apply(confirm=False)`
- Move incomplete work to next sprint — `q.where(in_sprint="sprint-3", status__not="done").set(in_sprint="sprint-4").apply(confirm=False)`

## Package Shape

- **Pure Python**, minimal dependencies. `pip install fmql`.
- **CLI** for terminal use and scripting.
- **Library** for embedding in larger systems.
- `describe` command for workspace introspection — shows all observed fields, their types across files, inconsistencies.
- Search backends beyond `grep` are separate packages that register through the `fmql.search_index` entry points: `pip install fmql-semantic` adds the `semantic` backend.
- MIT licensed, open source.

## Status

Built and released. `fmql` is published on PyPI, and semantic search ships as the separate `fmql-semantic` package. The examples above show the API as built; each package's CHANGELOG records what each release changed.
