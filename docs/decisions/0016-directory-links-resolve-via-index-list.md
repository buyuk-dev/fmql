---
id: 0016
title: Directory links resolve via a configured index-file list
status: accepted
date: 2026-05-17
context_task: 0034
---

## Context

ADR [0015](0015-source-relative-markdown-link-resolution.md) corrected
markdown-link resolution to source-relative-by-default. It explicitly deferred
*directory-as-index* resolution: a target like `[gtm](../gtm/)` would still
dangle because the parse-time `_normalize_target` would see an empty last
segment (after the trailing slash), find no `.` in it, and append `.md` —
producing `../gtm/.md`, which doesn't exist.

Real vaults use trailing-slash links to point at "the section about X" without
naming a specific file inside. Every upstream tool that renders markdown
resolves these: mkdocs treats `[x](foo/)` as `foo/index.md`; Hugo and Jekyll
do similar; GitHub follows directory listings. fmql's own convention is
`WORKSPACE.md` for section roots — `business/competition/WORKSPACE.md` is the
section's canonical front page.

Two shapes of vault need to coexist:

1. **fmql-native**: section roots are `WORKSPACE.md`. A trailing-slash link
   should resolve there.
2. **Imported** (mkdocs, GitHub-rendered docs, exported wikis): section roots
   are `index.md` or `README.md`. A trailing-slash link should resolve there,
   without requiring the author to rename files or rewrite links on import.

A single-name config ("the directory index is *this* file") forces one or the
other. A mixed vault — fmql-native sections plus imported subtrees — wants
both.

## Decision

### 1. Trailing slash is the directory signal at parse time

`_normalize_target` (in `packages/fmql/src/fmql/markdown_links.py`) detects
`decoded.endswith("/")` *before* the `.md` auto-append step and returns the
decoded path unchanged. The trailing slash survives into
`MarkdownLinkTarget.target` and tells the resolver "this is a directory
reference, probe the index list instead of doing a direct file lookup."

The ordering is: fragment strip → query strip → unquote → trailing-slash check
→ (else) `.md` auto-append on extensionless last segment. So
`[x](foo/#section)` and `[x](foo/?q=1)` both reduce to `foo/` and route to
directory resolution.

### 2. Resolution: shared path computation, then index probe

`resolve_markdown_link` factors the existing leading-`/` vs source-relative
path computation into a small helper `_resolve_workspace_path(target,
source_pid)`. Both file-mode and directory-mode resolutions call it. Directory
mode then iterates `workspace.directory_link_indexes` and returns the first
`<resolved_dir>/<name>` (or just `<name>` at the workspace root) that exists
in `workspace.packets`.

Walks-above-root behavior is unchanged: the helper returns `None` and the
directory resolution short-circuits to an empty resolution.

### 3. `directory_link_indexes` is an ordered workspace-wide list

Default order: `("WORKSPACE.md", "index.md", "README.md")`.

- `WORKSPACE.md` first because it's fmql's documented section-root convention.
  fmql-native vaults get directory-link resolution for free without writing
  config.
- `index.md` second covers mkdocs and Hugo imports.
- `README.md` last covers GitHub-rendered docs and exported wikis.

The list is workspace-wide (single `fmql.directory_link_indexes` key in
`WORKSPACE.md` frontmatter, with a `directory_link_indexes=…` kwarg override
on `Workspace.__init__`). One mixed vault, one config, no per-section
declarations.

### 4. `ConfigError` for invalid input

A new `ConfigError(FmqlError)` is added to `fmql/errors.py`. (The
`fmql-semantic` package already had one; it's lifted to the core so both
packages share it, and `fmql-semantic/errors.py` re-exports.)
`read_directory_link_indexes` raises `ConfigError` for non-list, empty list,
or any non-string / empty-string item. Existing
`pytest.raises(FmqlError)` patterns continue to work since `ConfigError` is a
subclass.

## Rationale

### Why an ordered list, not a single name

A single-name config forces authors to either rename files (`README.md` →
`WORKSPACE.md`) or rewrite links on import. An ordered list lets one
workspace config serve both shapes — fmql-native sections find `WORKSPACE.md`,
imported sections find `index.md` or `README.md`, neither tree needs
modification. The first-match semantics make each directory resolve to a
single, deterministic file: there's no ambiguity to diagnose when an imported
subtree happens to also contain a `WORKSPACE.md` (the fmql-native file wins,
which matches author intent in the vast majority of cases — and an
explicit-filename link `[x](foo/README.md)` always trumps the directory
form).

### Why `WORKSPACE.md` first by default

It's fmql's existing convention. The motivating vault (`business/competition/WORKSPACE.md`)
uses it for section roots; the README already documents it as a configuration
file. Defaulting to it means fmql-native vaults get directory links for free
without touching `WORKSPACE.md`'s `fmql:` block. Putting `index.md` first
would optimize for the imported case at the cost of the native one — wrong
polarity for a tool whose own convention is `WORKSPACE.md`.

### Rejected: "search the directory for any `.md`"

A more flexible rule would be "if no configured name matches, pick any `.md`
inside the directory." Rejected for two reasons:

1. **Non-deterministic.** "Any `.md`" gives no resolution rule for picking
   one when several exist. Alphabetical fallback works but propagates filesystem
   layout into link semantics in a way that surprises authors. Adding a file to
   a directory could silently retarget every trailing-slash link pointing into
   it.
2. **Diagnostic clarity.** When a link fails today, the warning lists the
   names tried (deferred to task 0035 — for now generic "unresolved"). With an
   "any `.md`" fallback, the failure mode becomes "neither WORKSPACE.md /
   index.md / README.md nor any of the 17 other files in the directory worked"
   — which isn't actionable. Explicit config beats an inscrutable wildcard.

### Why config-only, no CLI flag

The index list is a property of the *vault* (how the author shaped their
files), not of an individual query. A CLI flag would let the same query
against the same vault return different graphs depending on flags — confusing
and bug-bait, same as ADR 0033's rationale for `markdown_link_resolver`.
Anyone needing a one-off override can pass the kwarg to `Workspace(...)`
via the Python API.

### Composition with task 0033 (pluggable strategies)

Either order works:

- **If 0034 lands first** (this task): index-lookup logic is in
  `resolve_markdown_link`. When 0033 lands, it lifts into
  `SourceRelativeResolver.resolve` as a self-contained "after normalize,
  before lookup" stage. The config key `directory_link_indexes` and the
  attribute `workspace.directory_link_indexes` stay stable through that
  refactor — strategy classes still consult the same workspace attribute.
- **If 0033 lands first**: directory-index resolution becomes a capability
  of every strategy that wants it (likely both `SourceRelativeResolver` and
  `WorkspaceRootResolver`), consulting the same workspace attribute.

No migration. The config key and behavior are stable across the refactor.

### Composition with task 0035 (kind-specific diagnostics)

Today, a failed directory resolution surfaces through the generic
`MarkdownLinkDiagnostic("unresolved", …)` channel — same as any other
dangling link. When task 0035 lands, the directory case gets its own kind
(`directory_no_index` or similar) with the list of names tried so the author
can either rename a file or extend the config. The resolution code doesn't
change; the classification is a diagnostic-layer enrichment.

## Consequences

- `[gtm](../gtm/)` and `[x](/docs/)` resolve when a configured index file
  exists inside the target directory.
- `Workspace` gains an immutable `directory_link_indexes: tuple[str, ...]`
  attribute. Read order: kwarg → `WORKSPACE.md` config → default tuple.
- `_normalize_target` no longer mangles trailing-slash targets into
  `dir/.md`. Existing tests for trailing slashes (none — the existing test
  for `Trailing slash, directory links: unchanged` in ADR 0015 §4 documented
  the dangling-as-today behavior; that paragraph is now historical).
- `ConfigError` lives in `fmql/errors.py`. `fmql-semantic` re-exports for
  back-compat with its existing imports.
- No CLI surface change. No new flag. The Python API gains the kwarg but
  existing call sites work unchanged.

## Alternatives considered

- **Single-name config (`directory_index: WORKSPACE.md`).** Rejected — forces
  rename-or-rewrite on import; doesn't serve mixed vaults.
- **Per-directory `.fmql-index` file naming the section root.** Rejected —
  fragile (loses the file → orphans every directory link) and adds vault
  surface area for marginal benefit over a single workspace-wide setting.
- **"Any `.md` in the directory" fallback after the configured list fails.**
  See rationale above.
- **Walk nested directories** (`gtm/` → `gtm/sub/WORKSPACE.md` when
  `gtm/WORKSPACE.md` is absent). Rejected — non-deterministic, surprising,
  and the explicit path is always available.
- **Treat `[label](dir)` (no trailing slash) as a directory reference when
  `dir/` is itself a directory in the workspace.** Rejected — the trailing
  slash is the explicit signal; without it, `dir` is a regular file lookup
  (and dangles correctly if no such file exists). Matches every upstream
  renderer's convention.
- **Per-field index lists.** Rejected — no real workspace needs different
  index files in different fields; the workspace-wide setting is sufficient.
- **HTML-style autoindex** (render a generated listing of the directory's
  contents). Rejected — not a vault-shaped concept; fmql produces a graph,
  not HTML.
