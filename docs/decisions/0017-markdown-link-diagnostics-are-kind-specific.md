---
id: 0017
title: Markdown-link diagnostics are kind-specific
status: accepted
date: 2026-05-17
context_task: 0035
---

## Context

Until this ADR, every dangling markdown inline link emitted the same generic
warning under `--diagnose`:

```
warning: link [...](X) in some/file.md (field 'mentions') matches no packet
```

That sentence is correct but conflates four authoring failure modes that
require different responses:

1. **Genuine typo or missing file.** Author wrote a path that just doesn't
   exist (`./notes/draft.md` placeholder).
2. **Walks above workspace root.** A `..`-prefixed path that pops past the
   workspace top. The file the author meant exists, but outside the indexed
   corpus.
3. **Absolute path outside workspace.** A leading-`/` path (or
   `Users/...`-shaped raw path) pointing to a system location that fmql by
   definition doesn't index.
4. **Workspace-rooted intent, source-relative syntax.** Authors trained on
   Obsidian wikilinks (vault-rooted) reach for the same path syntax in
   markdown links and forget that markdown is source-relative. The author
   wrote `[x](competition/reports/foo.md)` from
   `business/competition/landscape.md`; source-relative gives
   `business/competition/competition/reports/foo.md` (doubled). A leading
   `/` would have resolved it. One-character fix.

A user reading a stderr stream of dozens of warnings can't triage them.

## Decision

### 1. Four kinds, detected at diagnose time

`MarkdownLinkDiagnostic.kind` is extended to a `Literal` of five values
(`ambiguous` kept for shape symmetry with `WikilinkDiagnostic`, even
though markdown-link resolution is single-candidate by construction per
ADR 0015 §3 and never fires):

- `unresolved` — generic miss; catch-all when no more specific kind applies.
- `above_root` — source-relative `..` segments pop past the workspace root.
  Detection: `normalize_relative_segments(combined.parts)` returned `None`
  (the same step the resolver already runs in `_resolve_workspace_path`).
- `missing_leading_slash` — source-relative resolution failed but a
  workspace-rooted lookup of the same raw target would have succeeded.
  Detection: dict membership check against `workspace.packets`. Skipped for
  targets that already start with `/` (a different miss kind) and for
  trailing-slash directory targets (the future `directory_no_index` kind).
- `outside_workspace` — leading-`/` or raw system-absolute-shaped path.
  Detection: first segment after any leading-`/` strip is in a fixed
  set of POSIX top-level names (`Users`, `home`, `tmp`, …), and no
  workspace packet's first segment matches (shadow exception).

Detection order is deterministic: `above_root` → `missing_leading_slash` →
`outside_workspace` → `unresolved`. Each subsequent kind is the fallback
when the prior signal doesn't fire.

### 2. `suggestion: Optional[str]` field for structured hints

`MarkdownLinkDiagnostic` gains a `suggestion: Optional[str] = None` field.
Currently only `missing_leading_slash` populates it — with the resolved
workspace-rooted pid (no leading `/`; the `/` is added by the formatter
when constructing the warning message). The default `None` is the
back-compat lever: existing five-arg positional constructions in tests
and downstream callers continue to compile unchanged.

### 3. Detection lives at the diagnostic layer, not the resolver

`resolve_markdown_link` is untouched. Classification is a diagnostic-layer
enrichment, called only when `--diagnose` (or `fmql.diagnose: true`) is
on. The hot path stays single-pass, deterministic, and free of
workspace-aware classification logic — matching ADR 0016 §"Composition
with task 0035" and the task spec's §"Detection logic" note.

## Rationale

### Why kind-detection at diagnose time, not resolve time

Resolution is on the query hot path — every traversal call walks every
link. Diagnostics fire only behind `--diagnose` or
`workspace.diagnose_default`. Putting classification in resolution would
slow every query in exchange for a feature 95% of queries don't use. The
diagnostic layer already iterates over every link with full context;
classification adds a constant per-link cost that's invisible to
non-`--diagnose` users.

### Why the `outside_workspace` heuristic, not a precise classifier

A precise classifier would need to know the filesystem layout outside the
workspace, which fmql by definition doesn't index. The heuristic
(first-segment-looks-system-absolute) catches the common cases
(`/Users/...`, `/home/...`, `/tmp/...`) without needing to be perfect.
The shadow exception (any packet pid starts with the segment) handles the
edge case where a workspace happens to have a `Users/` top-level
directory.

Misclassifications fall through to `unresolved`, which is the safe
default. The point isn't to perfectly categorize every miss — it's to
give the author actionable signal for the cases that are unambiguous.

Case sensitivity is load-bearing: macOS-style segments (`Users`,
`Volumes`, `System`) are capitalized, Linux-style (`home`, `tmp`, `var`)
are lowercase. A case-insensitive check would inflate the false-positive
rate when a workspace happens to have a lowercase `home/` directory.

### Why `missing_leading_slash` warrants its own kind

It's the single most common authoring mistake on a vault mixing
wikilinks (vault-rooted by convention) and markdown links
(source-relative by CommonMark). Authors muscle-memory the wikilink
syntax into markdown-link form and get a dangling edge they can't
debug from the warning text. Surfacing the exact fix — "type a `/`
here" — converts a confused user into a fixed link in seconds. The two
extra membership checks at diagnose time are trivial.

### Why a `suggestion` field rather than encoding the hint in the message

Consumer code (a future CLI auto-fix command, IDE plugins, link-doctor
sweeps over a vault) can act on a structured `Optional[str]` without
parsing English. Encoding the hint as `"did you mean /foo.md?"` inside
the message string would force consumers to re-parse the diagnostic
text. Separating the data (`suggestion`) from the presentation (the
formatter's `"did you mean [...](/{suggestion})?"`) keeps both stable
across format-string evolution.

### Why the enum is extensible rather than complete

Future kinds extend the `Literal` additively. `directory_no_index`
(trailing-slash to a directory with no configured index file) was added
this way after task 0034 landed — see "Composition with task 0034"
below. `ambiguous_basename` for wikilinks if their diagnostic taxonomy
ever needs to grow would follow the same pattern. The `suggestion` field
already carries hint payloads in a kind-agnostic way; new kinds reuse
the same data shape (or add their own defaulted field, as
`tried_indexes` did for `directory_no_index`). No breaking changes.

## Composition with task 0034

Task 0034 (directory link resolution) shipped trailing-slash → index-file
probing via `workspace.directory_link_indexes`. A trailing-slash miss
initially surfaced as `unresolved` — same as any other dangling link.

The `directory_no_index` kind has since been added additively: the
directory path resolves, the trailing-slash signal is present, but no
configured index file (`WORKSPACE.md`, `index.md`, `README.md` by
default) was found inside it. `MarkdownLinkDiagnostic` carries the
resolved directory path in `suggestion` and the ordered list of probed
filenames in a new `tried_indexes: tuple[str, ...] = ()` field, so the
warning spells out both the location the resolver looked at and the
exact names the author can rename to / extend the config with.
Classification order is `above_root` → `directory_no_index` →
`missing_leading_slash` → `outside_workspace` → `unresolved`; the
`above_root` check fires first so an `..`-walks-above-root with a
trailing slash still classifies as `above_root` rather than getting
misattributed to the directory case.

## Composition with task 0033 (open)

If/when the pluggable resolver strategy from task 0033 lands,
`missing_leading_slash` becomes a no-op under `WorkspaceRootResolver`:
every path is workspace-rooted by default, so the leading slash would
change nothing. The classifier should branch on the active strategy:
if workspace-rooted, skip the leading-slash heuristic. One conditional,
forward-compatible. No conditional is added today because no strategy
abstraction exists yet — adding dead code now in anticipation of a
hypothetical future is the wrong polarity.

## Consequences

- `MarkdownLinkDiagnostic` public dataclass gains a sixth defaulted field
  (`suggestion: Optional[str] = None`). Positional five-arg constructions
  continue to work.
- Warning text changes for three of the four kinds. The `unresolved`
  message is unchanged. Release-note item; not API-breaking, but visible
  to anyone scraping warnings.
- `format_markdown_link_warning` becomes an `if`/`elif` chain matching
  the kind. Parallel structure to `format_wikilink_warning`.
- `_normalize_relative_segments` in `markdown_links.py` is renamed to
  `normalize_relative_segments` (public) so the classifier in
  `diagnostics.py` reuses the same `..`/`.` walk rather than duplicating
  it. No call sites change.

## Alternatives considered

### Single generic message with sub-codes appended

E.g. `warning: link ... matches no packet [code: above_root]`. Rejected
— consumer code would parse the bracketed code out of the message
string; a structured `kind` field is the same shape as `WikilinkDiagnostic`
already exposes.

### Detection at resolve time

Already covered — hot-path cost, no benefit for non-`--diagnose` queries.

### Levenshtein-style "did you mean Notebook.md?" suggestion

Out of scope per the task spec. Open-ended (every miss could spawn N
suggestions); revisit only if real workspaces benefit from it. The kinds
defined here are deterministic, not approximate.

### Storing `suggestion` as `Optional[PacketId]`

Tempting because the only current consumer is `missing_leading_slash`
and the value *is* a pid. Rejected — `str` is more general. A future
`directory_no_index` kind might suggest a config snippet (e.g.,
`"add 'INDEX.md' to directory_link_indexes"`), and an
`outside_workspace` kind for known migration patterns might suggest a
workspace-relative path. `str` accommodates both without a second
optional field per kind.

### Distinguishing "file exists but isn't `.md`" from "file doesn't exist"
within `outside_workspace`

fmql indexes `.md` only; from its view both are indistinguishable. The
unified message ("points outside workspace") is correct in both cases.

### Detecting an `outside_workspace` shadow against arbitrary prefixes,
not just first-segment

Multi-segment prefix detection (e.g., `home/me/notes/...` is a workspace
sub-prefix) is plausible but the false-positive cost is low — the first
segment is the discriminator on POSIX in practice. If real workspaces
trip on it, refine later; the conservative "first segment only" rule
fails safely.

## Notes

The classifier's `outside_workspace` heuristic uses the **raw** target's
first segment when the target doesn't start with `/`, and the
**stripped** first segment when it does. The motivating asymmetry is
that a raw `Users/...`-shaped target survives source-relative resolution
as a miss (`source_dir/Users/...` doesn't exist), and the author's
intent was clearly "I wrote a system path" — checking the raw shape
catches that. This matches the spec's §"Tests" requirement to cover both
leading-`/` and `Users/...`-shaped raw input.
