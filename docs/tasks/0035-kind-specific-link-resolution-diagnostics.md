---
id: 0035
title: Kind-specific markdown-link resolution diagnostics
status: done
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [diagnostics, markdown, links, ux]
depends_on: [0032]
phase: diagnostics
---

## Goal

Every markdown-link resolution failure currently emits the same generic warning:

```
warning: link [...](X) in some/file.md (field 'mentions') matches no packet
```

That sentence is correct but uninformative — it conflates four genuinely different failure modes, all of which need different responses from the author:

1. **Genuine typo or missing file.** The author wrote a path that just doesn't exist (`./path/note.md` placeholder in a draft).
2. **Walks above workspace root.** A `..`-prefixed path that pops past the workspace top (`../../../../../Projects/imouse/...` from a vault file). The file the author meant exists, just outside the workspace.
3. **Absolute path outside workspace.** A leading-`/` path that doesn't fall under workspace root (`/Users/michal/Projects/imouse/common/runtime.py` from a vault file). Same root issue as 2, different syntax.
4. **Would resolve workspace-rooted, doesn't resolve source-relative.** The most common authoring mistake: the author wrote `[x](competition/reports/foo.md)` *from* `business/competition/landscape.md`, intending workspace-rooted semantics. Source-relative gives `business/competition/competition/reports/foo.md` (doubled). Workspace-rooted lookup of the same string would succeed. This is fixable with a one-character edit (`competition/...` → `/business/competition/...`).

Running `--diagnose` on a real vault produces dozens of warnings mixing all four kinds, with nothing to triage. A user reading the output can't tell which warnings are "fix your link," which are "your link points outside the workspace by design," and which are "you wrote a non-portable link that needs a leading `/`."

This task makes the diagnostic kind-specific so the warning text answers "why doesn't this resolve, and what should I do about it."

## Acceptance criteria

### Diagnostic types

- [ ] Extend `MarkdownLinkDiagnostic.kind` (in `fmql/diagnostics.py`) beyond the current `unresolved` / `ambiguous` set:
  - `unresolved` — generic miss (file doesn't exist, current behavior). Catch-all when no more specific kind applies.
  - `above_root` — the source-relative join contains `..` segments that pop past the workspace root. Captured by checking the normalize-step return value (already `None` per ADR 0015).
  - `outside_workspace` — leading `/` or system-absolute path; the resolved workspace-relative form has at least one segment that doesn't correspond to any prefix in `workspace.packets`. Heuristic: if no packet id starts with the first segment of the resolved path AND the first segment looks system-absolute-ish (`Users`, `home`, `tmp`, `private`, …), classify as `outside_workspace`. Otherwise fall through to `unresolved`.
  - `missing_leading_slash` — source-relative resolution failed, but a workspace-rooted lookup of the same raw target (with leading `/` notionally added) would have succeeded. The fix-hint is the exact string to use.
- [ ] `MarkdownLinkDiagnostic` gains a `suggestion: Optional[str]` field for kind-specific hints (e.g., for `missing_leading_slash`, the corrected `/path` string). Optional so existing kinds don't carry baggage.

### Detection logic

- [ ] `diagnose_markdown_links` walks each unresolved link and classifies it. Classification order: `above_root` (deterministic, no extra workspace lookup) → `missing_leading_slash` (one extra `workspace.packets` membership check) → `outside_workspace` (cheap segment heuristic) → `unresolved` (fallback).
- [ ] `resolve_markdown_link` is *not* changed — resolution stays single-pass and deterministic. The kind detection is a diagnostic-layer enrichment, called only when `--diagnose` is on. No runtime cost on the resolution hot path.

### Warning format

- [ ] `format_markdown_link_warning` emits a tailored message per kind:
  - `unresolved`: unchanged — `warning: link [...](raw) in source.md (field 'X') matches no packet`.
  - `above_root`: `warning: link [...](raw) in source.md (field 'X') walks above workspace root — target is outside the indexed corpus`.
  - `outside_workspace`: `warning: link [...](raw) in source.md (field 'X') points outside workspace — absolute paths to external locations don't resolve`.
  - `missing_leading_slash`: `warning: link [...](raw) in source.md (field 'X') matches no packet — did you mean [...](/{resolved})? (leading slash anchors at workspace root)`.
- [ ] All four messages preserve the source file and raw link text so users can still grep their files to find the offending occurrence.

### Tests

- [ ] In `packages/fmql/tests/test_diagnostics_markdown_links.py`:
  - Each kind has at least one positive test (link constructed to trigger that kind exactly).
  - One negative test per kind verifying it doesn't fire for the other patterns.
  - `missing_leading_slash` test pins that the suggested fix string is the resolved workspace-rooted path (with the leading `/`).
  - `outside_workspace` test covers both leading-`/` and `Users/...`-shaped raw input (when the leading slash gets stripped by ADR 0015 resolution and the result still doesn't match anything sensible).
  - Snapshot test on `format_markdown_link_warning` output for each kind so regressions in wording are caught.

### Docs

- [ ] README: "Markdown inline links" section gains a "Diagnostic kinds" subsection listing the four kinds with one-line descriptions and an example warning each.
- [ ] New ADR (next available): "Markdown-link diagnostics are kind-specific." Captures: why detection lives in the diagnostic layer (not resolution — keep the hot path simple), why heuristics for `outside_workspace` (no perfect classifier; explicit failure modes win over a single catch-all), why a `suggestion` field rather than encoding suggestions in the message string (consumer code can act on it; future CLI auto-fix command can pick it up).
- [ ] `make format && make lint && make test` clean.

## Notes

### Why the `missing_leading_slash` kind is worth a separate detection

It's the single most common authoring mistake on a vault mixing wikilinks and markdown links. Authors trained on Obsidian wikilinks (vault-rooted) reach for the same path syntax in markdown links and forget that markdown is source-relative. Surfacing the exact fix — "type a `/` here" — converts a confused user into a fixed link in seconds. The two extra `workspace.packets` membership checks at diagnose time are trivial.

### Why the `outside_workspace` heuristic and not a precise classifier

A precise classifier would need to know the filesystem layout outside the workspace, which fmql by definition doesn't index. The heuristic (first-segment-looks-system-absolute) catches the common case (`/Users/...`, `/home/...`, `/tmp/...`) without needing to be perfect. Misclassifications fall through to `unresolved`, which is the safe default. The point isn't to perfectly categorize every miss — it's to give the author actionable signal for the cases that are unambiguous.

### Why kind-detection at diagnose time, not at resolve time

Resolution is on the hot path (every traversal call walks every link). Diagnostics fire only behind `--diagnose` or `workspace.diagnose_default`. Putting the classification in resolution would slow every query in exchange for a feature 95% of queries don't use. The diagnostic layer already iterates over every link with full context; classification adds a constant per-link cost that's invisible to non-`--diagnose` users.

### Composition with task 0034

If task [0034](0034-directory-link-resolution.md) lands first, a fifth kind (`directory_no_index`) makes sense: the directory exists, the link is trailing-slash, but no configured index file was found. The warning would list the index filenames tried so the author can either add one or extend the config. Worth bundling into this task's ADR even if 0034 ships later — the kind enumeration should be designed for the union.

### Composition with task 0033

If the pluggable resolver strategy lands (task [0033](0033-pluggable-link-resolution-strategies.md)), kind detection runs against whichever strategy is active. For `WorkspaceRootResolver` users, `missing_leading_slash` becomes a no-op (every path is workspace-rooted by default). The detection code should be strategy-aware: if the active strategy is workspace-rooted, skip the leading-slash heuristic entirely. One conditional branch.

## Out of scope

- Wikilink diagnostics. They share the `WikilinkDiagnostic` shape but the failure-mode taxonomy is different (basename ambiguity is the main wikilink-specific case). Separate task if/when needed.
- Auto-fix: a CLI command that rewrites the offending links. Diagnostics surface the suggestion; rewriting is the author's call.
- Suggestions for typo'd paths (Levenshtein-style "did you mean Notebook.md?"). Open-ended; revisit only if real workspaces benefit.
- Suggestions for ambiguous link cases (markdown links are unambiguous by syntax — see ADR 0014 §2 contrast with wikilinks).
- Distinguishing "file exists but isn't `.md`" from "file doesn't exist at all" for `outside_workspace`. fmql doesn't index non-`.md` files; both are indistinguishable from fmql's view. The unified message ("points outside workspace") is correct in both cases.
