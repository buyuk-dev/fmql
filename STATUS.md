---
session_id: 7a4785ad-1b57-479e-abdf-2e0aa9a9da5b
task_id: '0035'
branch: feature/kind-specific-link-resolution-diagnostics
phase: done
started: '2026-05-17T09:03:12Z'
---
Task **0035 — Kind-specific markdown-link resolution diagnostics** finalized.

Branch: `feature/kind-specific-link-resolution-diagnostics`. Plan: `~/.claude/plans/get-started-on-task-rosy-manatee.md`. ADR: [`docs/decisions/0017-markdown-link-diagnostics-are-kind-specific.md`](docs/decisions/0017-markdown-link-diagnostics-are-kind-specific.md).

## Outcome

- **`packages/fmql/src/fmql/diagnostics.py`** — `MarkdownLinkDiagnostic.kind` Literal extended with three new failure modes (`above_root`, `missing_leading_slash`, `outside_workspace`) via the named alias `MarkdownLinkDiagnosticKind`; gained `suggestion: Optional[str] = None` for structured fix hints (defaulted so existing five-arg positional constructions keep compiling). New module constant `_SYSTEM_ABSOLUTE_FIRST_SEGMENTS` (case-sensitive POSIX top-level names — `Users`, `home`, `tmp`, …) drives the `outside_workspace` heuristic. Three private helpers: `_would_resolve_workspace_rooted(target, workspace)` (the `missing_leading_slash` signal — workspace-rooted lookup of the raw target succeeds), `_looks_outside_workspace(target, workspace)` (first-segment heuristic with shadow exception when a workspace packet legitimately starts with the segment), and `_classify_markdown_link_miss(link, workspace, source_pid)` (the dispatcher; ordering `above_root` → `missing_leading_slash` → `outside_workspace` → `unresolved`). `diagnose_markdown_links._record` calls the classifier on resolution miss; `format_markdown_link_warning` rewritten as a kind-keyed `if`/`elif` chain emitting the four tailored messages.

- **`packages/fmql/src/fmql/markdown_links.py`** — `_normalize_relative_segments` un-privated to `normalize_relative_segments`. Single source of truth for the `..`/`.` walk; the classifier reuses it without duplicating the segment-collapse logic.

- **ADR 0017 (`docs/decisions/0017-markdown-link-diagnostics-are-kind-specific.md`)** — three decisions captured: (1) four kinds, detected at diagnose time only — `resolve_markdown_link` stays single-pass on the hot path; (2) deterministic detection ordering with each subsequent kind as the fallback when the prior signal doesn't fire; (3) `suggestion: Optional[str]` field for structured hints rather than encoding them in message strings, so future consumer code (auto-fix command, IDE plugins, link-doctor sweeps) can act on the data without parsing English. Composition notes for task 0034 (already landed — `directory_no_index` is the obvious fifth kind, additive Literal extension, deferred to a follow-up) and task 0033 (open — `missing_leading_slash` becomes a no-op under `WorkspaceRootResolver`; one conditional branch when the strategy abstraction lands). Six alternatives considered with explicit rejection rationale, including Levenshtein "did you mean Notebook.md?" (open-ended, per task §Out of scope) and storing `suggestion` as `Optional[PacketId]` (less general than `Optional[str]`).

- **README** (`packages/fmql/README.md`) — new `##### Diagnostic kinds` subsection inside "Markdown inline links → Directory links": one-line description plus an example warning per kind, cross-link to ADR 0017.

- **Tests (+10 in `tests/test_diagnostics_markdown_links.py`):**
  - Positive: `above_root` for excessive `..`, `above_root` for trailing-slash directory walks, `missing_leading_slash` with suggestion pin (resolved pid, no leading `/`), `outside_workspace` for leading-`/` system paths, `outside_workspace` for raw `Users/...`-shaped input.
  - Negative: `missing_leading_slash` falls through to `unresolved` when workspace-rooted lookup also misses; `outside_workspace` falls through to `unresolved` when a workspace packet shadows the segment (`Users/profile.md` exists).
  - Warning-format pins: per-kind key-phrase + source + raw substring presence for `above_root`, `outside_workspace`, `missing_leading_slash`.
  - Existing six tests (incl. `test_directory_link_with_no_index_surfaces_as_unresolved`) stay green because `suggestion` defaults to `None` and trailing-slash directory targets short-circuit the `missing_leading_slash` branch.

- **Workflow housekeeping:** archived prior STATUS body (task 0034 outcome) to `docs/changelog/0015.md`; flipped task 0035 to `done` with today's date (2026-05-17); updated `docs/roadmap.md` Phase: parser.

## Verification

- `make format` — reformatted `diagnostics.py` (one return statement). Rerun clean after fixing the resulting long-line.
- `make lint` — first run flagged the reformatted `outside_workspace` return as 104 chars (limit 100); split across two lines, rerun clean.
- `make test` — `fmql` 810 passed (was 800 before, +10 from the new kind-specific tests), `fmql-semantic` 56 passed.

## Notes

- **Three reuse-review observations cleared as intentional.** The classifier's `above_root` recomputes the same `PurePosixPath(source_pid).parent / rel; normalize_relative_segments(combined.parts)` math that `resolve_markdown_link` just ran — but plumbing a richer `MarkdownLinkResolution` upstream would leak classification logic into the hot path, which ADR 0017 explicitly forbids. `_would_resolve_workspace_rooted` could in principle call `_resolve_workspace_path("/" + target, "<dummy>")` to share path math, but the dummy `source_pid` + `"/"` concatenation reads worse than the current direct call. `format_markdown_link_warning`'s `if`/`elif` chain reads cleaner than a dispatch table because `missing_leading_slash` interpolates `d.suggestion` and `ambiguous` falls outside the chain entirely.

- **One efficiency observation deferred.** `_looks_outside_workspace` does `any(pid.split("/", 1)[0] == first for pid in workspace.packets)` — O(n) per call. But the iteration only runs after the `_SYSTEM_ABSOLUTE_FIRST_SEGMENTS` membership check filters out the overwhelming majority of misses (most authoring mistakes don't start with `Users/`, `home/`, `tmp/`, …), and the diagnostic path is opt-in via `--diagnose`. Caching first-segments on the workspace would bloat the surface for diagnostic-only use; revisit if real `--diagnose` runs surface latency complaints.

- **`directory_no_index` deferred per ADR composition note.** The task's §"Composition with 0034" suggested a fifth kind for trailing-slash directory links where no configured index file is found, since task 0034 has landed. The ADR documents this as future work; the existing `test_directory_link_with_no_index_surfaces_as_unresolved` and `test_directory_link_absent_directory_surfaces_as_unresolved` pins stay green by design — today's behavior is preserved, the future kind will take a slice of cases out of `unresolved` cleanly via additive Literal extension.

- **Strategy-aware classification deferred per ADR composition note.** When task 0033 (pluggable resolver strategies) lands, `missing_leading_slash` becomes a no-op under `WorkspaceRootResolver` — every path is workspace-rooted by default, so the slash would change nothing. The classifier should branch on the active strategy at that point. No conditional today: no strategy abstraction exists yet, and adding dead code in anticipation is the wrong polarity.

- **Out of scope per task and ADR 0017:** wikilink-diagnostic taxonomy (basename ambiguity is a separate shape, separate task); auto-fix CLI command (diagnostics surface the suggestion, rewriting is the author's call); Levenshtein-style "did you mean Notebook.md?" suggestions (open-ended); ambiguous-case suggestions for markdown links (unambiguous by syntax per ADR 0014); distinguishing "file exists but isn't `.md`" from "file doesn't exist at all" within `outside_workspace` (fmql only indexes `.md`; both surface identically as "points outside workspace", which is correct).
