---
id: 0037
title: "`fmql view` command — open Cytoscape viewer with subgraph output"
status: open
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [cli, subgraph, viewer, cytoscape, ergonomics]
depends_on: []
phase: cli
---

## Goal

`examples/viewer.html` is a single-file Cytoscape viewer that renders a `.cyjs` graph dropped into it. To see a subgraph today, an author has to:

1. Run `fmql subgraph '…' --format cytoscape -w ./vault > /tmp/g.cyjs`.
2. Open `examples/viewer.html` in a browser (locate the file, drag-and-drop the cyjs onto it).
3. Repeat the drag-and-drop every time the query changes.

That's three context switches for what should be one command. The viewer is good, the friction is in getting data into it. Make it a CLI subcommand:

```bash
fmql subgraph 'MATCH (n) RETURN n' --follow mentions --format cytoscape -w ./vault | fmql view
# — opens the rendered graph in the default browser, one pipeline.
```

This closes the loop between query and visualization for the most common interactive use case (eyeballing a vault's mention graph) and removes `examples/viewer.html` as a manual-instruction footnote in the README.

## Acceptance criteria

### CLI surface

- [ ] New typer subcommand `fmql view`:
  ```
  fmql view [INPUT]
                  [--output PATH]
                  [--no-open]
  ```
- [ ] **INPUT resolution** (in order):
  1. Positional `INPUT` argument: path to a Cytoscape JSON file (`.cyjs` or `.json`). `-` is an explicit stdin sentinel (idiomatic CLI convention).
  2. No positional given AND stdin is not a TTY: read JSON from stdin.
  3. No positional AND stdin is a TTY: write an empty viewer (no data injected) and open it. Drag-and-drop still works — same behavior as today's `examples/viewer.html`.
- [ ] **Accepted formats**: both `{elements: {nodes, edges}}` (Cytoscape canonical) and `{nodes, edges}` (fmql `--format raw`) are accepted. The viewer's existing `json.elements || json` handling means no conversion is needed in the CLI; just pass the JSON through.
- [ ] **Output**:
  - Default: write the rendered HTML (viewer + injected data) to a temp file under the system tempdir (`tempfile.mkstemp` with `.html` suffix), print the path to stderr, open it via `webbrowser.open`.
  - `--output PATH` / `-o PATH`: write to `PATH` instead of a temp file. Implies `--no-open` (the user asked for the file; opening would be presumptuous). Print the path to stdout for shell-piping.
  - `--no-open`: skip the browser open even for the default temp-file case. Useful in CI / headless environments. Path still printed to stdout for downstream consumption.
- [ ] **Errors**:
  - Invalid JSON in input → typer exit code 1 with the parse error on stderr.
  - File doesn't exist → typer exit code 1 with a clear "no such file" message.
  - `webbrowser.open` returns False (no browser configured) → don't crash; print the path to stderr with a "open manually:" hint and exit 0.

### Asset packaging

- [ ] Move the canonical viewer HTML to `packages/fmql/src/fmql/assets/viewer.html` so it ships with the installed package. `fmql view` reads it via `importlib.resources` (or `pathlib.Path(__file__).parent / "assets" / "viewer.html"` if that's the project's existing convention).
- [ ] Data injection: the renderer reads the asset, inserts a `<script>window.__FMQL_GRAPH__ = {…};</script>` block immediately before the existing `<script>` block that creates Cytoscape, and writes the result to the output path. No template engine — straightforward string concat or `Template.safe_substitute`. The viewer's existing JS picks up `window.__FMQL_GRAPH__` if defined and calls `loadGraph(window.__FMQL_GRAPH__, '<stdin>' | input filename)`; otherwise it falls back to the current drop-zone behavior. One new conditional in the viewer.
- [ ] `examples/viewer.html` becomes a thin reference copy that gets regenerated from the packaged asset on each `make` run (or is removed entirely if the implementer prefers single-source-of-truth — the CLI invocation covers the same demo use case). Document the chosen approach in the ADR.

### CommonMark / accessibility

- [ ] The viewer asset stays self-contained (CDN scripts as today). Offline-bundled scripts are a future task; this one is about plumbing the CLI, not redesigning the viewer.
- [ ] Browser auto-opens via `webbrowser.open`. Fallback for non-TTY environments / SSH sessions: print the path and exit cleanly. No daemonized server.

### Tests

- [ ] In `packages/fmql/tests/cli/`:
  - File input → output file contains a `<script>window.__FMQL_GRAPH__` block with the parsed JSON.
  - Stdin input (via the typer test runner's `input=` parameter) → same.
  - `-` positional → reads from stdin.
  - `--output PATH` writes to PATH, does not open, prints PATH on stdout.
  - `--no-open` writes to temp, does not open, prints path on stdout.
  - No input + TTY stdin → emits an empty-data viewer (no `__FMQL_GRAPH__` injection). The HTML still loads.
  - Invalid JSON in stdin → exit 1, parse error on stderr.
  - Non-existent file → exit 1, "no such file" message on stderr.
- [ ] Browser-open side effect: monkeypatch `webbrowser.open` in tests; assert it's called with the output path in the default mode, not called when `--output` or `--no-open` is set.

### Docs

- [ ] README: replace the existing `examples/viewer.html` instructions with a `fmql view` section showing the pipe-from-subgraph workflow, the `--output` use case (save HTML for later), and the `--no-open` use case (CI / headless). One example each.
- [ ] New ADR (next available): "Graph visualization is a CLI subcommand, not a separate tool." Captures: why a static-HTML-with-embedded-data approach over a local HTTP server (no port management, no lifetime, file persists for sharing), why `webbrowser.open` over forking a system command (cross-platform), why the asset lives in the package vs. a separate `fmql-viewer` package (one install, one tool), and the single-source-of-truth question for `examples/viewer.html`.
- [ ] `make format && make lint && make test` clean.

## Notes

### Why static HTML + browser open, not a local server

A local HTTP server (`uvicorn`, `python -m http.server`, etc.) would allow live reload, multi-graph navigation, and richer interactions. But it introduces port management (race conditions, conflicts), process lifetime (when does the server stop?), and security considerations (binding to localhost only, but still). Static HTML with embedded data is:

- **Self-contained.** The output file is shareable — email it, drop it in a Slack channel, save it to a vault directory. Anyone with a browser can open it.
- **Stateless.** No server to kill, no port to coordinate, no lifetime question.
- **Deterministic.** Same input → same HTML, byte-for-byte. Easy to diff between runs.

If live-reload becomes a real need (e.g., watching a vault and re-rendering on change), that's a follow-up task with its own ADR — and probably a separate `fmql watch view` command rather than retrofitting `fmql view`.

### Why pipe-from-subgraph, not built-in cypher

A `fmql view --cypher 'MATCH …'` shortcut was considered and rejected for v1:

- The pipe already works: `fmql subgraph … | fmql view`. UNIX-shaped composition is the project's existing idiom (every other fmql command pipes).
- Embedding cypher in `view` duplicates flags (`--follow`, `--depth`, `-w`) across two commands. The DRY answer is to keep them where they live.
- Future ergonomics: a top-level `fmql graph` macro that runs `subgraph | view` in one shot is plausible if usage warrants. Defer.

### Why packaged asset, not external download

The viewer is a single self-contained HTML file (~5 KB plus CDN scripts). Packaging it with fmql means `pip install fmql` ships everything needed for `fmql view`. No "download the viewer separately" step, no version skew between viewer and CLI.

The trade-off: every fmql install carries the viewer asset whether or not the user runs `fmql view`. The 5 KB cost is negligible compared to the dependency tree fmql already carries.

### Why `webbrowser.open`, not a system command

`webbrowser.open` is cross-platform (macOS → `open`, Linux → `xdg-open`, Windows → `start`), stdlib, no extra dependency. The alternative — calling `open`/`xdg-open`/`start` directly — would duplicate stdlib logic and break on platforms `webbrowser` already handles.

Failure mode: `webbrowser.open` returns False if no browser is configured (headless server, container without DISPLAY). The CLI catches this and prints the file path so the user can open it manually (e.g., via SCP + their local browser).

## Out of scope

- **Offline-bundled JS** (Cytoscape, fcose, cose-bilkent vendored inside the asset). Future task; the current CDN approach works for any vault author with internet. A workspace running entirely offline can mirror the CDN scripts manually for now.
- **Live reload** on file/query change. Needs a server; see "Why static HTML" above.
- **`fmql view --cypher`** shortcut. Use the pipe; revisit if friction proves real.
- **Multi-graph views** (tabs, splits). The viewer renders one graph at a time; rendering multiple would be a viewer-side change.
- **Persistent layouts** (saved per-vault force-directed positions). Future task; the layout is recomputed on each load.
- **Authentication / sharing model.** The output HTML is a local file. If you put it on a public server, that's your call — fmql doesn't ship a server.
- **Replacing `examples/viewer.html` entirely.** The implementer chooses: keep it as a regenerated reference copy (good for first-look discoverability in the repo) or remove it (CLI covers the same use case). Both are valid; the ADR captures the choice.
