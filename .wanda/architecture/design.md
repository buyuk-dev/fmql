# Design

FMQL has two interfaces a person uses:

| Interface | Kind | Where it is defined | Run and captured here |
|---|---|---|---|
| `fmql` | Command line (text) | `packages/fmql/src/fmql/cli/` | Run against a copy of `examples/vault_1/`. As a text interface it is described, not screenshotted. |
| Graph viewer | Web page (graphical), a standalone example | `examples/viewer.html` | Run in headless Chromium; four screenshots in `.wanda/architecture/design/` |

There is no desktop app, mobile app, server or web app.

Two other surfaces are not interfaces in this sense, but shape how the CLI is used:

- **The Python library** (`from fmql import Workspace, Query`) is a programming interface. It is mapped in `architecture.md` ("Interfaces").
- **The agent skills** are instructions for coding agents that drive the CLI on a person's behalf: `packages/fmql/skills/fmql/SKILL.md` and `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`. They are described under the CLI below.

The `fmql-semantic` plugin has no interface of its own. A person uses it through `fmql index --backend semantic` and `fmql search --backend semantic`.

## Command line: `fmql`

### How it is built

- **Framework.** The CLI is a Typer app, `app` in `packages/fmql/src/fmql/cli/main.py`, installed as the console script `fmql = "fmql.cli.main:app"`.
  - There is one module per command group, `packages/fmql/src/fmql/cli/cmd_*.py`.
  - Shared behaviour lives in `cli/_run.py`: workspace resolution, the `--fast`/`--strict` options, the confirm prompt, the edit flow and exit codes.
  - `cli/_paths.py` handles paths on stdin, and `cli/_coerce.py` coerces `--option` values.
- **What Typer and Rich draw.** Typer renders `--help`, usage errors and uncaught exceptions through Rich: boxed panels, wrapped to the terminal width.
  - Typer's defaults apply: `rich_markup_mode="rich"` and pretty exceptions on.
  - Typer also adds `--install-completion` and `--show-completion`.
- **What fmql prints itself.** Everything else goes through `typer.echo` as plain text. The code uses no `secho`, no `typer.style`, no Rich objects and no ANSI codes. fmql adds no colour.
- **No arguments.** `fmql` alone prints the top-level help and exits 2 (`no_args_is_help=True`).
- **Top-level help.** The description is "FrontMatter Utilities — query and edit directories of frontmatter files." The epilog points to `fmql describe`:

  > Tip: run `fmql describe -w <workspace>` to inspect observed frontmatter fields and value types — the canonical way to see what's in your workspace and pick the right resolver for each reference field.

### Commands

Commands are listed in the order `fmql --help` shows them, which is the order of registration in `main.py`.

| Command | What it does | Arguments and main options | Default output |
|---|---|---|---|
| `query QUERY` | Runs a Cypher-subset query. It also runs SET/REMOVE when the query has them. | `QUERY` is Cypher, or `-` to read packet ids from stdin.<br>`-f paths\|rows\|json`<br>`--follow FIELD`, `--depth` (default `1`), `--direction forward\|reverse`, `--include-origin`<br>`--search TEXT`, `--index BACKEND` (default `grep`), `--index-location LOC`<br>`--resolver path\|uuid\|slug\|id`, `--diagnose`<br>`--dry-run`, `--yes`, `--limit N` | `paths` for a single-variable RETURN, `rows` otherwise |
| `describe` | Summarises the fields, types and top values in a workspace. | `-f text\|json`, `--top N` (default 5) | text |
| `update QUERY [-]` | Edits packets. `QUERY` must have SET or REMOVE and no RETURN or ORDER BY. | A trailing `-` limits the first MATCH variable to ids read from stdin.<br>`--resolver`, `--diagnose`, `--dry-run`, `--yes` | Diff and summary (see "The edit flow") |
| `subgraph QUERY` | Collects the reachability closure around the seeds that `QUERY` returns. | `--follow FIELD` (required, repeatable)<br>`--depth` (default `*`), `--direction`, `--resolver`<br>`--include-origin/--no-include-origin` (default on)<br>`--ids-only`, `--format raw\|cytoscape` | One JSON document (`raw`) |
| `search QUERY` | Runs a search backend. | `--backend` (default `grep`), `--index LOC`, `-k N` (default 10), `-f paths\|rows\|json`, `--option KEY=VALUE` (repeatable) | `paths` |
| `index` | Builds an index for an indexed backend. | `--backend NAME` (required)<br>`--out LOC`, `--filter CYPHER`, `--field F` (repeatable), `--force`<br>`--option KEY=VALUE`, `-f text\|json` | Five text lines |
| `list-backends` | Lists the search backends that were discovered. | `-f text\|json` | One tab-separated line per backend |
| `serialize PATH` | Writes one document as `{header, body}`. | `-f json\|yaml`<br>`-w` makes `PATH` workspace-relative; without `-w`, the file is opened as given | JSON, indent 2 |
| `deserialize` | Reads `{header, body}` on stdin and writes markdown to stdout. | `-f json\|yaml` | Markdown |
| `version` | Prints the `fmql` version. | none | `0.3.0` |

#### Shared options

- **`--workspace/-w ROOT`** is on every command that reads a workspace. It is not on `list-backends`, `version` or `deserialize`. It defaults to the current directory.
  - A missing path fails with `error: workspace not found: <path>`.
  - A file fails with `error: expected directory, got file: <path>`.
- **`--fast` and `--strict`** are on every command except `list-backends` and `version`. Both have long help texts, defined once in `cli/_run.py`.
- **`--format`** takes a different set of values on each command (see the table). It has the short form `-f` on every command except `subgraph`.

#### How option names vary between commands

- **`--index` means two things.** On `query` it is a backend name, and the location is `--index-location`. On `search` it is the location, and the backend is `--backend`.
- **Traversal defaults differ.** `--depth` defaults to `1` on `query` and to `*` on `subgraph`. `--include-origin` defaults to off on `query` and to on on `subgraph`.
- **Help text is missing on `update`.** Its `--dry-run` and `--yes` have none, while the same options on `query` do.
- **`-k`** on `search` has no long form.
- **The plugin's settings** are never separate flags. They are passed as `--option KEY=VALUE`, for example `--option model=…`, `--option sparse_only=true` and `--option env=PATH`.

### Output

- **Streams.** stdout carries data only. Everything else goes to stderr: warnings, the edit summary, `!!` error lines, the confirm prompt and `error:` lines. This is why output can be piped.
- **Paths.** Packet ids are workspace-relative POSIX paths with no `./`, the same form on stdout and on stdin. So `fmql query … -f paths | fmql query - -w …` and `… | fmql update '…' - -w …` compose (ADR `docs/decisions/0019-cli-stdin-dash-reads-packet-ids.md`).
  - On stdin, blank lines and `#` lines are skipped.
  - A path outside the workspace is an error.
- **Order.** Rows are sorted by packet id unless the query has an ORDER BY, so the same input gives the same output.

#### Formats

| Format | Shape |
|---|---|
| `paths` | One packet id per line. |
| `rows` | Tab-separated cells. A null is empty, booleans are `true`/`false` and dates are ISO. A `count(x)` query prints the bare number. On `search`, each row is `<id>\t<score, 6 decimals>\t<snippet>`. |
| `json` (`query`, `search`) | NDJSON, one object per line: `{"id", "frontmatter"}`, `{"columns", "row"}`, `{"count": n}` or `{"id", "score", "snippet"}`. Non-ASCII text is kept as it is (`ensure_ascii=False`). |
| `subgraph` | One JSON document on one line: `{"nodes", "edges"}`. With `--format cytoscape` it is `{"elements": {"nodes": [{"data"}], "edges": [{"data"}]}}`, the file the graph viewer opens. |
| `describe -f json`, `serialize -f json` | Indented JSON (indent 2). |
| `index` text | Five lines: `indexed N packet(s)`, `skipped N packet(s)`, `removed N packet(s)`, `elapsed N.NNNs`, `location …`. |
| `list-backends` text | `name\tkind\tversion\tmodule:Class`. A backend that fails to load shows `(unloadable: …)` in place of kind and version. With no backends: `(no backends registered)`. |

#### Examples

These were captured on 2026-12-15 against a copy of `examples/vault_1/`.

`fmql describe` pads field names to one width and puts two spaces between the parts of a line. A `range=` appears for numbers and dates, and a `top:` list when there are scalar values:

```
workspace: /private/tmp/fmql-design-run/vault
  packets: 6
  no-frontmatter: 0

fields:
  title         present=6  types={str: 6}  top: Index (1), Borealis (1), Atlas (1), Pick Postgres for Atlas storage (1), Bob (1)
  status        present=3  types={str: 3}  top: planning (1), active (1), accepted (1)
  contributors  present=2  types={list: 2}
  joined        present=2  types={date: 2}  range=[2024-03-01..2025-01-15]  top: 2025-01-15 (1), 2024-03-01 (1)
  ...
```

`fmql query 'MATCH (a)-[:owner]->(b) RETURN a, b'` prints rows:

```
projects/Atlas.md	team/Alice.md
projects/Borealis.md	team/Bob.md
```

`fmql list-backends`, with both packages installed:

```
grep	scan	0.3.0	fmql.search.backends.grep:GrepBackend
semantic	indexed	0.1.3	fmql_semantic.backend:SemanticBackend
```

### The edit flow (preview, confirm, write)

`query` with SET/REMOVE and `update` go through `cli/_run.py::run_plan` and `EditPlan.apply` (`packages/fmql/src/fmql/edits.py`).

- **Preview.** The preview is a plain unified diff with headers `--- a/<pid>` and `+++ b/<pid>`, 3 lines of context and no colour. A file whose edit fails is listed as `!! <pid>: <message>` and left unchanged.
- **Summary.** It is always the last line, on stderr: `N changed, N skipped (error), N no-op`.
- **Default (no flag).**
  1. The `!!` lines are printed to stderr.
  2. The `!!` lines and the diff are printed to stdout.
  3. `Apply these changes? [y/N] ` is printed to stderr and read from `/dev/tty`, so redirecting stdout does not hide it. Only `y` or `yes` (any case) accepts.
  4. On a decline, `aborted.` is printed and the exit code is 2.
- **No terminal.** Without a terminal the prompt fails: it prints `error: no terminal for confirmation; use --yes`, then `aborted.`, and exits 2.
- **`--dry-run`.** The `!!` lines go to stderr, the diff to stdout and the summary to stderr. Nothing is written, and the exit code is 0.
- **`--yes`.** No diff is printed: only the `!!` lines and the summary. Files are written.
- **No changes.** When nothing would change, the summary alone is printed. The exit code is 0, or 1 if every file errored.

`--dry-run` output, captured:

```
--- a/projects/Atlas.md
+++ b/projects/Atlas.md
@@ -1,6 +1,6 @@
 ---
 title: Atlas
-status: active
+status: paused
 owner: '[[team/Alice]]'
 contributors:
   - '[[team/Bob]]'
1 changed, 0 skipped (error), 0 no-op
```

A per-file error, with `--yes`:

```
!! Index.md: cannot add str and int
0 changed, 1 skipped (error), 0 no-op
```

### Messages

#### Errors

- **Format.** `error: <message>` on stderr, with exit code 2. A message is one line and mostly lower-case, says what was wrong, and often names the fix. Examples seen:
  - `error: workspace not found: /nope`
  - `error: CREATE is not supported in fmql cypher subset`
  - `error: Unknown backend: 'nope'. Available: grep, semantic.`
  - ``error: backend 'grep' is a scan backend; nothing to build. Use `fmql search --backend grep ...` instead.``
  - `error: missing embedding model: set FMQL_EMBEDDING_MODEL, --option env=path/to/.env, or --option model=<litellm-model>. Pass --option sparse_only=true to skip embeddings.`
  - From `fmql-semantic` (`packages/fmql-semantic/src/fmql_semantic/storage/meta.py`): ``index format_version=… is incompatible … Rebuild with `fmql index ... --backend semantic --force`.``
- **Cypher parse errors.** These run over several lines: Lark's message, the query with a `^` under the failing column, and an `Expected one of:` list of token names (`NULL_KW`, `ESCAPED_STRING`, `DATE_OFFSET`, …).

#### Usage errors

Typer reports a bad option value or a missing argument as `Usage: fmql <cmd> [OPTIONS] …`, then `Try 'fmql <cmd> --help' for help.`, then a Rich box titled `Error`. The exit code is 2.

#### Warnings

Link diagnostics (`packages/fmql/src/fmql/diagnostics.py`) write `warning:` lines to stderr. They appear only with `--diagnose` or `fmql.diagnose: true` in `WORKSPACE.md`, but always on `subgraph` (ADR 0018). There are three kinds:

- **Resolver mismatch.** It spans several lines, indented by two spaces, and ends with a YAML snippet to paste:
  ```
  warning: field 'relates_to' has 1 unresolved value(s) across 1 packet(s)
    observed as list[str] in 1 packet(s)
    sample: 'Borealis'
    bound resolver: path
    fix: add to WORKSPACE.md frontmatter:
      fmql:
        resolvers:
          relates_to: uuid
  ```
- **Wikilinks.** For example: `warning: wikilink [[Ghost]] in Index.md (field 'mentions') matches no packet`, or `… is ambiguous; picked X (alternates: …)`.
- **Markdown links.** There is one wording per miss kind: `unresolved`, `above_root`, `outside_workspace`, `missing_leading_slash` (with a `did you mean [...](/path)?` hint) and `directory_no_index` (listing the index names tried). See ADR 0017. `packages/fmql/README.md` ("Diagnostic kinds") gives an example line for each of these five kinds.

#### Other messages, in other styles

- **Library warnings.** Library code raises some warnings with `warnings.warn`, and they reach the terminal as Python's own warning text: the source file's absolute path, the line number, `UserWarning: …`, then the line of code. Examples:
  - a file skipped for bad YAML (`skipped b.md: invalid YAML frontmatter: …`);
  - an invalid number or date read as text (`a.md: '2024-13-45' is not a valid number or date; read as text`);
  - `fmql-semantic` truncating a packet.
- **Plugin load failures** are written by `print` in `packages/fmql/src/fmql/search/registry.py`: `fmql: failed to load search backend '<name>' from '<value>': <error>`.
- **Rerank fallback.** It is a `logging` warning from `fmql_semantic.reranker`. No logging is configured, so Python's last-resort handler prints the bare message.
- **Tracebacks.**
  - An exception that is not an `FmqlError` prints Typer's Rich traceback and exits 1. For example, `fmql search x --backend semantic --index <missing file>` ends with `FileNotFoundError: index not found: <path>`.
  - With `FMQL_DEBUG` set, `index` and `search` re-raise `FmqlError`s with a traceback too.
- **Progress bar.** `fmql index --backend semantic` shows a tqdm bar on stderr while embedding, labelled `embedding`, with the unit `pkt`. It appears only when stderr is a terminal and the `progress` extra is installed (`packages/fmql-semantic/src/fmql_semantic/progress.py`).

#### Exit codes

| Code | Meaning |
|---|---|
| 0 | Success, or a dry run that rendered |
| 1 | Every file in an edit plan errored; or an uncaught non-`FmqlError` exception |
| 2 | An `FmqlError`, a usage error, an aborted or impossible confirm, or `fmql` run with no command |

#### Words that are out of date

- **`fmql update` names a removed command.** Its errors point to `fmql cypher`, which no longer exists: `update requires a SET or REMOVE clause; use 'fmql cypher' for read-only queries`, and `… use 'fmql cypher' for projections` (`packages/fmql/src/fmql/cli/cmd_update.py`). The read command is `fmql query`.
- **`--option` coercion error.** A value starting with `[` or `{` gets `list/dict-shaped value … — use ':=' for JSON parsing, or quote the string` (`packages/fmql/src/fmql/cli/_coerce.py`). No option accepts `:=`.
- **`today()` does not parse.** `packages/fmql/skills/fmql/SKILL.md` (lines 172, 176, 245, 248) and `packages/fmql/README.md` ("Editing & safety") use `today()` in examples. The grammar accepts only the sentinel form `today+0d`.

### Agent skills

- **`packages/fmql/skills/fmql/SKILL.md`**:
  - when to reach for fmql rather than grep;
  - the command surface;
  - a Cypher cheatsheet, traversal, and "Workspace introspection — always start here" (`describe`);
  - bulk edits (preview with `--dry-run`, then apply with `--yes`);
  - "Output formats for agent parsing", workflows and gotchas.
- **`packages/fmql-semantic/skills/fmql-semantic/SKILL.md`**: setup, the index → search workflow, the output shape, retrieval modes, rerank, cost, and how to pipe hits into other `fmql` commands.

Both use YAML frontmatter with `name` and `description`, the trigger text an agent matches on. They are in the source distributions but not in the wheels, and nothing checks them against the code (see `architecture.md`).

## Graph viewer: `examples/viewer.html`

### What it is and how it runs

- **One file.** It is a single HTML page with inline CSS and JS, and it is not part of either package.
- **Libraries.** It loads `cytoscape@3.30.2`, `layout-base@2.0.1`, `cose-base@2.2.0`, `cytoscape-fcose@2.2.0` and `cytoscape-cose-bilkent@4.1.0` from `cdn.jsdelivr.net`. It has no build and no local copies of those scripts.
- **Input.** It shows a graph file written by `fmql subgraph --format cytoscape`. `examples/README.md` ("Visualize the graph") gives the command for the sample vault:

  ```bash
  fmql subgraph "MATCH (n) RETURN n" \
    --follow mentions --follow owner --follow contributors --follow relates_to \
    --depth '*' --ids-only --format cytoscape -w examples/vault_1 > /tmp/vault_1.cyjs
  ```

  The person then opens the page in a browser from disk, and picks or drops the `.cyjs` (or `.json`) file.

### Screens

The page has one screen, a full-window graph canvas with a floating toolbar. What it shows changes with these states.

#### Empty (on open)

![Viewer on open, no file loaded](design/viewer-empty.png)

- The toolbar holds, in order:
  - `file` (a file picker, `.cyjs,.json`);
  - `layout` (a select, default `fcose (force, packs components)`);
  - a `hide isolated nodes` checkbox;
  - `search` (a search box with the placeholder `filter nodes`);
  - the status text `drop a .cyjs file anywhere`.
- A centred grey hint reads `drop a .cyjs file anywhere on this page`.

#### Graph loaded

![Viewer with the vault_1 graph loaded](design/viewer-graph.png)

- **Nodes** are blue rounded rectangles labelled with the packet id (`data.id`).
- **Edges** are curved arrows labelled with the field (`data.field`), coloured by field name.
- **Status** shows `<file name> — N nodes (N isolated), N edges`, here `vault_1.cyjs — 6 nodes (0 isolated), 17 edges`.
- **Hint.** The drop hint is hidden and does not come back.
- **Zoom.** The graph is fitted to the window (`cy.fit`, padding 30). A small graph is therefore zoomed in, which makes its labels large and lets edge labels overlap, as in the capture.

#### Search active

![Viewer with search "team" matching two nodes](design/viewer-search.png)

- **Matching.** Typing filters on node ids, case-insensitively, as a substring.
- **Matches** turn orange (`#ff8c00`) with a dark-red border and a bold label. The match count appears after the box (here `2`).
- **Dimming.** The matches and their direct neighbours stay at full opacity; everything else drops to 12%.
- **No match.** The whole graph is dimmed.

#### Parse error

![Viewer after loading a file that is not JSON](design/viewer-parse-error.png)

- **Message.** A file that is not valid JSON sets the status to `parse error: <browser's JSON error>`.
- **Graph.** The graph already on screen stays.
- **Layout.** A long message wraps onto a second toolbar row.

#### States not captured

- **Drag-over.** While a file is dragged over the page, the canvas background turns light blue (`#eef6ff`).
- **Offline.** With jsDelivr unreachable, the page still draws its toolbar and hint, but picking a file does nothing. The only sign is a console error, `cytoscape is not defined`, which was checked by blocking the CDN in the headless run.

### Moving between states

| Action | Result |
|---|---|
| Open the page | Empty |
| Pick a file with `file`, or drop one anywhere | Graph loaded (or Parse error) |
| Load another file | Replaces the graph, then reapplies the search and the isolated-node filter |
| Change `layout` | Reruns the layout on the visible elements. The choices are `fcose`, `cose-bilkent`, `cose`, `breadthfirst`, `concentric`, `grid` and `circle`, none animated. `fcose` and `cose-bilkent` are randomised, so positions change on every run. |
| Tick `hide isolated nodes` | Hides nodes with degree 0 and reruns the layout |
| Type in `search` | Search active |
| `/` anywhere | Focuses and selects the search box |
| `Enter` in search | Zooms to the matches (padding 50) |
| `Escape` in search | Clears the search |

### How the screenshots were taken

- **Data.** On 2026-12-15, `fmql subgraph` (the command above) was run on a copy of `examples/vault_1/` in `/tmp`.
- **Browser.** The page was opened from disk in Chromium's headless shell, from this machine's Playwright browser cache (`~/Library/Caches/ms-playwright/chromium_headless_shell-1255`).
  - It was driven by Playwright 1.57.0 for Python, run with `uv run --no-project --with playwright==1.57.0` from a scratch folder outside the repository. Nothing was installed into the project.
  - The viewport was 1280×800.
  - The file was loaded through the file input.
  - The CDN was reachable.
- **Variation.** Node positions are random, so a new capture will differ in layout.

## Design principles

### Written down

- **`docs/design.md`, "Core design decisions":**
  - truly schemaless, with types only as YAML gives them;
  - relationships defined by the query, not a schema;
  - one Cypher-compatible grammar for filters, patterns, traversal and edits;
  - pluggable search;
  - surgical edits that touch only frontmatter and keep formatting and comments.

  The same file's CLI examples (`fmql query ./project 'status = "active"'`, a `File` class) describe an interface that no longer exists (see `architecture.md`).
- **`docs/plugins.md`, "Design principles":**
  1. one protocol, many backends;
  2. entry points, not config files;
  3. no new non-stdlib dependencies in core;
  4. indexes are plugin-defined, behind an opaque location string;
  5. "Fail gracefully. Missing deps, missing config, or incompatible index versions produce actionable errors, not stack traces."
- **`packages/fmql/README.md`:**
  - "No configuration, no schema, no setup."
  - "Every edit previews a unified diff and prompts before writing." The "Safety model" paragraph adds: `--dry-run` previews, `--yes` skips the prompt, and the prompt reads `/dev/tty` so it survives redirection.
  - "Workspace-relative paths everywhere", so path lists pipe between commands.
- **ADRs that set interface behaviour** (`docs/decisions/`):
  - 0001, `fmql cypher` merged into `fmql query`;
  - 0017, markdown-link diagnostics are kind-specific ("why doesn't this resolve and what should I do about it");
  - 0018, `subgraph` emits resolver warnings unconditionally;
  - 0019, `-` reads packet ids from stdin.
- **`packages/fmql/skills/fmql/SKILL.md`:** start with `describe`; preview before every bulk edit; pick `json` or `paths` output for parsing.

### Shown by the interface

- **Data on stdout, everything else on stderr.** Output pipes into `jq`, `fzf` or another `fmql` call. The README's hero GIF shows `fmql search … | fzf -m` feeding an `fmql update … -`.
- **Plain, parseable text.** Tab-separated rows, NDJSON, one id per line, and no colour from fmql itself. Rich styling appears only in Typer's help, usage errors and tracebacks.
- **Writes are safe by default.** Every write shows a diff and asks, unless `--yes` is given. A dry run is always available. Each file is all or nothing, written through a temp file and a rename.
- **Deterministic output.** Rows come sorted by packet id unless ORDER BY says otherwise.
- **Errors name the fix.** Messages are lower-case and one line, and often give a fix: `use --yes`, `pass --out explicitly`, `Rebuild with … --force`, or the resolver-mismatch warning's `WORKSPACE.md` snippet.
- **Few verbs.** All edits go through Cypher in `update`/`query`. The `set`, `append`, `remove`, `rename` and `toggle` commands were removed in 0.3.0, and plugin settings are `--option KEY=VALUE`, not new flags.
- **Diagnostics are opt-in.** `--diagnose` or `fmql.diagnose` turns them on. `subgraph` is the exception.
- **Written for agents as well as people.** There are agent skills, the help epilog points to `describe`, and every reading command has a `json` output.

## Styling

### Command line

- **Colour.** fmql's own output has none. Typer's help and error panels use Rich's default box drawing and highlighting, which follow the terminal's colour support and width.
- **Text conventions:**
  - Prefixes are lower-case: `error:` and `warning:`, plus `!!` for a file an edit skipped.
  - Continuation lines are indented by two spaces.
  - Counts are written with `(s)`, as in `packet(s)` and `value(s)`.
  - Rows are tab-separated, and indented JSON uses 2 spaces.
  - Help texts use an em dash ("FrontMatter Utilities — …"), and option help lists choices as `a | b | c`.
- **Where it is defined.** No style file exists. The strings are in `packages/fmql/src/fmql/cli/*.py`, `packages/fmql/src/fmql/diagnostics.py`, `packages/fmql/src/fmql/describe.py` (`format_text`) and `packages/fmql/src/fmql/edits.py` (`preview_*`, `summary`).

### Graph viewer

All styling is inline in `examples/viewer.html`: a `<style>` block for the page, and the `style` array passed to `cytoscape({...})` for the graph.

- **Type.** `system-ui, sans-serif` throughout. Sizes:
  - toolbar 13px;
  - drop hint 18px;
  - node labels 11px, wrapped at 120px;
  - edge labels 9px.
- **Spacing.**
  - Toolbar: 12px from the top-left, padding 8px × 12px, gap 12px between controls, radius 6px, shadow `0 1px 4px rgba(0,0,0,.1)`, and wrapping within `100vw − 24px`.
  - Nodes: padding 8px.
  - Layouts: padding 30px.
- **Colours:**

  | Use | Value |
  |---|---|
  | Canvas | `#fafafa` |
  | Canvas while dragging a file | `#eef6ff` |
  | Toolbar background | `white` |
  | Status text | `#666` |
  | Drop hint | `#999` |
  | Node fill / label | `#5b8def` / `#222` |
  | Edge (default) and its arrow | `#aaa`, width 1.5, triangle arrow, bezier curve |
  | Edge label / its background | `#666` / `#fafafa` |
  | `mentions` edges | `#bbb` |
  | `owner` edges | `#e07a5f` |
  | `contributors` edges | `#81b29a` |
  | `relates_to` edges | `#f2cc8f` |
  | Search match fill / border | `#ff8c00` / `#c0392b` (2px), bold label |
  | Dimmed elements | opacity 0.12 |

  The edge colours are keyed to the field names of `examples/vault_1/`. Fields from any other workspace are drawn in the default `#aaa`.
- **Components.** Nodes are `round-rectangle` and sized to their label. The controls are native, unstyled HTML (file input, select, checkbox, search input), so they look like the browser's own.
- **Icons, logo, favicon.** None.

### README visuals

- **The hero GIF**, `packages/fmql/docs/hero.gif`:
  - **File.** 954×455 pixels, 556 frames, about 46 s. It was added in commit `88d22b9`.
  - **What it shows.** A recording of a dark macOS terminal:
    1. `bat` on a task file;
    2. `fmql search "tech debt, refactoring, cleanup" --backend semantic … | fzf -m --preview …`;
    3. an `fmql update` that adds a `tech-debt` tag, showing its diffs and `Apply these changes? [y/N]`;
    4. the result in `git diff`.
  - **Where it is used.** The README shows it from `raw.githubusercontent.com/buyuk-dev/fmql/main/…`. Its alt text describes a shorter flow ("cat a frontmatter task file, then run a Cypher-shaped `fmql update`…").
  - **Source.** No script or recording source for it is in the repository.
- **Badges** at the top of `packages/fmql/README.md` come from shields.io (PyPI version, Python versions, MIT licence in blue), plus the GitHub Actions CI badge.

## Brand guidelines and design files

The repository has none of these:

- brand guide;
- logo;
- icon set;
- colour palette or design tokens;
- stylesheet;
- design files (Figma, Sketch or similar);
- terminal-recording scripts (such as VHS `.tape`).

The visual material is limited to:

- `packages/fmql/docs/hero.gif`;
- the inline styles of `examples/viewer.html`;
- the README badges.

`docs/design.md` is a product design document (goals, query and edit model), not a visual one.

The name is written "FMQL" in titles and `fmql` for the command and the packages. The tagline appears in two forms:

- "A schemaless query engine and editor for directories of frontmatter (markdown + YAML) files" in `packages/fmql/README.md`, and in a near-identical wording in `docs/design.md`;
- "FrontMatter Utilities — query and edit directories of frontmatter files" in the CLI's help.
