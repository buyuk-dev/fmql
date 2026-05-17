---
session_id: d7540712-d626-4fee-a598-0517d0368d36
task_id: '0032'
branch: feature/markdown-inline-links-support
phase: done
started: '2026-05-17T03:21:29Z'
---
Task **0032 — Markdown inline links (`[text](path.md)`) as graph edges** finalized.

Branch: `feature/markdown-inline-links-support`. Plan: `~/.claude/plans/get-started-on-task-noble-ember.md`. ADR: [`docs/decisions/0014-markdown-inline-links-fuse-with-wikilinks-under-mentions.md`](docs/decisions/0014-markdown-inline-links-fuse-with-wikilinks-under-mentions.md).

## Outcome

- **New `packages/fmql/src/fmql/markdown_links.py`** (pure parse + resolve, no Workspace state):
  - `BODY_INLINE_LINK_RE = (?<!!)\[label\]\(url\)` — negative lookbehind keeps image syntax (`![label](image.png)`) out of the mentions stream.
  - `WHOLE_VALUE_INLINE_LINK_RE = ^\s*\[label\](url)\s*$` — anchored both ends for frontmatter scalar / list item dispatch.
  - `_normalize_target(raw)` — strip → `://` reject (external) → `#…` strip → `?…` strip → `urllib.parse.unquote` (percent decode) → append `.md` if absent. Order matters; documented inline.
  - `MarkdownLinkTarget(raw, target)` and `MarkdownLinkResolution(target, candidates)` shaped to mirror the wikilink types.
  - `parse_body_markdown_links(body)`, `match_whole_value_markdown_link(value)`, `resolve_markdown_link(link, workspace)`. Resolution is **path-form only**, direct `workspace.packets` membership — no basename-stem fallback (that's a wikilink convention).

- **`packages/fmql/src/fmql/edges.py`** — `iter_body_markdown_link_targets` mirrors the wikilink/embed iterators. The previously-parallel `if field == MENTIONS_FIELD / elif EMBEDS_FIELD` branches collapsed into a single dict-driven dispatch — `_BODY_TARGET_ITERATORS_BY_FIELD` maps each field to the tuple of body-source iterators that contribute (`MENTIONS_FIELD → (wikilink, markdown-link)`, `EMBEDS_FIELD → (embed,)`), surfaced via `iter_body_targets_for_field`. Both `iter_forward_targets` and `Workspace.reverse_index` consume the helper, so cross-syntax union and dedup work identically forward and reverse. `resolve_item` gains a `match_whole_value_markdown_link` check after the existing wikilink check — three mutually-exclusive paths per frontmatter item (wikilink whole-value → markdown-link whole-value → resolver fallback).

- **`packages/fmql/src/fmql/workspace.py`** — `_body_markdown_links: dict[PacketId, list[MarkdownLinkTarget]]` cache populated in `_scan` (separate regex pass from `parse_body_links` because the markdown regex shape differs enough that a unified pass would be more complex than worth it — flagged but consciously kept per ADR 0014), cleared in `rescan`, exposed via `body_markdown_links(pid)`. `reverse_index` simplified to the dict-driven dispatch; the old `MENTIONS_FIELD` / `EMBEDS_FIELD` imports are no longer needed at this site.

- **`packages/fmql/src/fmql/diagnostics.py`** — `MarkdownLinkDiagnostic(kind, source, field, raw, candidates)` mirrors `WikilinkDiagnostic` in shape but is a separate type so the formatter doesn't need to inspect raw shape to choose the user-facing label. `diagnose_markdown_links(workspace, fields)` walks body markdown links for `mentions` and frontmatter whole-value items for any field, parallel to `diagnose_wikilinks`. `format_markdown_link_warning` renders `link [...]({raw})` (ASCII `[...]` to match the wikilink/embed warning style). `diagnose_field` short-circuits whole-value markdown-link items alongside the existing wikilink short-circuit so frontmatter `related: ["[a](A.md)"]` doesn't double-count as a resolver miss. `emit_resolver_warnings` emits the new diagnostic stream after the existing wikilink stream.

- **ADR 0014 (`docs/decisions/0014-markdown-inline-links-fuse-with-wikilinks-under-mentions.md`)** — four decisions captured: (1) body inline-link edges fuse with wikilinks under `mentions` (the opposite of the embeds split in ADR 0013, because semantic intent matches across the two syntaxes); (2) path-form-only resolution (no basename-stem fallback); (3) separate `MarkdownLinkDiagnostic` type even though the edge layer fuses (source-syntax distinction lives at the diagnostic layer for grep affordance); (4) percent-decode for markdown links only (Obsidian doesn't encode wikilinks). Nine alternatives considered with explicit rejection rationale, including the "separate `links` edge type" path that would have mirrored embeds.

- **README** (`packages/fmql/README.md`) — new `#### Markdown inline links` subsection inside the existing "Wikilinks (Obsidian compatibility)" section: union semantics, frontmatter symmetry, parse-time exclusions (`://`, anchor-only, image), path-form resolution rules, percent-decoding note (markdown-only), parser scope (balanced brackets/parens only — no nesting, no angle-bracket URLs, no reference-style, no autolinks). Cross-links to ADR 0014.

- **Tests (+56 across 4 modules + fixture extension):**
  - `tests/test_markdown_links.py` (+24 incl. parametrize × 3): body parsing (single/multiple/image-skip/extensionless/percent-encoded/fragment-strip/query-strip/external-skip/anchor-skip/empty/whitespace-only/path-form/fragment+query combined), whole-value matching (scalar/whitespace/partial-reject/non-string-reject/image-reject/external-reject/anchor-reject/percent), resolution (path-form/missing/nested/percent-decoded/no-basename-fallback pin).
  - `tests/test_traversal_markdown_links.py` (+14): body forward, cross-syntax dedup, distinct targets two-edge, dangling drop, external/image/anchor no-edge pins, reverse adjacency, frontmatter scalar (`canonical`), frontmatter mixed list (`related`), mutual exclusion vs. resolver, Cypher MATCH variants.
  - `tests/test_diagnostics_markdown_links.py` (+8): body unresolved, frontmatter whole-value unresolved, silence on clean, format string, `emit_resolver_warnings` integration, `maybe_emit_warnings` silent/firing pair, `diagnose_field` skip pin.
  - `tests/cli/test_query_cmd_markdown_links.py` (+5): CLI `MATCH (a)-[:mentions]->(b)` with dedup, `--follow mentions` includes markdown links, `MATCH (a)-[:canonical]->(b)`, `--diagnose` surfaces the warning, no-`--diagnose` silence.
  - `tests/conftest.py`: `obsidian_vault_ws` extended with `MdLinks.md` (body cases — simple, extensionless, percent-encoded, fragment, query, external-skip, anchor-skip, image-skip, dangling), `MdMixedRef.md` (wikilink + markdown-link to fresh `Notebook.md` target — dedup pin), `MdScalarRef.md` (frontmatter `canonical` whole-value), `MdListRef.md` (mixed `related` list), and three new target packets (`Notebook.md`, `extra.md`, `My Note.md`).

- **Workflow housekeeping:** archived prior STATUS body (task 0031 outcome) to `docs/changelog/0013.md`; flipped task 0032 to `done` with today's date (2026-05-17); updated `docs/roadmap.md` Phase: parser to reflect the new status.

## Verification

- `make format` — reformatted five files (`edges.py`, `diagnostics.py`, `conftest.py`, `test_markdown_links.py`, `test_diagnostics_markdown_links.py`) on first pass; rerun clean.
- `make lint` — first run flagged two long-line docstrings (`reverse_index`, `maybe_emit_warnings`) after the one-line trim; shortened both and rerun clean.
- `make test` — `fmql` 763 passed (was 707; +56 from the new markdown-link tests across four modules), `fmql-semantic` 56 passed.

## Notes

- **Dict-driven body-source dispatch realised the "right shape" predicted by changelog 0013.** The previous /simplify pass (task 0031) noted that the parallel `if field == MENTIONS_FIELD … elif field == EMBEDS_FIELD …` branches in `edges.iter_forward_targets` and `Workspace.reverse_index` were below the abstraction threshold at two sources, with a comment that "when task 0032 lands a third edge source the right shape will become visible. Pinned-by-omission." Adding markdown links as a *third source unioning into the existing mentions field* exposed the shape: a dict mapping field → tuple of body-source iterators, surfaced via `iter_body_targets_for_field`. Net −18 lines across both files, single extension point if a future fourth source lands.

- **No cross-module regex fusion.** `workspace._scan` now makes two regex passes per file at load — one for wikilinks+embeds (combined via `parse_body_links`), one for markdown links. /simplify flagged this as a 2x increase in body-parse work, but fusing across `wikilinks.py` and `markdown_links.py` would require cross-module coupling (sharing private `_from_match` helpers) for microseconds saved on typical vaults. Per-module regex coherence (each module owns one syntax family) wins. Documented in ADR 0014.

- **Diagnostic type stayed separate (no `_make_diagnostic` helper).** Reuse-review proposed a shared `_make_diagnostic(DiagnosticType, src, field, link, res)` helper to consolidate the unresolved/ambiguous branching across `diagnose_wikilinks` and `diagnose_markdown_links`. Net savings ~3 lines, while costing a 5-arg helper signature that obscures the call site. Kept the two `_record` closures as-is; the duplication is real but below the threshold.

- **`iter_body_*` factory NOT extracted.** Three near-duplicate 4-line iterator functions in `edges.py` (one per body syntax). Reuse-review proposed `_iter_body_targets(workspace, pid, get_links, resolve_fn)` factory. Net savings ~3 lines, while introducing callable-parameter indirection that's harder to read at the call site than three named functions. Per CLAUDE.md "three similar lines is better than a premature abstraction" — and the dict-driven dispatch above already eliminated the more meaningful duplication.

- **External-URL filter is `://` substring only.** `mailto:foo@example.com` doesn't contain `://`, so it falls through to path resolution (and becomes a dangler with a diagnostic). Documented in README and ADR 0014 as a v1 trade-off: `://` covers the overwhelming majority of external links; configurable filtering before evidence of need is over-design.

- **Percent-decoding asymmetry (markdown-only, not wikilinks) is load-bearing.** Obsidian writes `[[My Note]]` literally; decoding wikilinks would silently change the behavior of any wikilink containing `%`. Markdown editors *do* encode (`[note](My%20Note.md)` is what VS Code / GitHub / Jekyll produce for spaces), so decoding-before-resolution is the right default there. The two syntaxes thus resolve `[[My%20Note]]` and `[note](My%20Note.md)` to different files — pinned by README and ADR.

- **Path-form resolution is strict** (no alphabetical tiebreak, no ambiguity diagnostic). `[s](Strategy)` resolves to `Strategy.md` at the workspace root *or nothing* — the path-shaped syntax is unambiguous by author intent. Wikilinks keep their basename-with-stem-index + ambiguity diagnostic because `[[Strategy]]` is genuinely ambiguous syntax. Pinned by `test_resolve_does_not_fall_back_to_basename`.

- **Out of scope per task and ADR 0014:** reference-style links (`[s][ref]` + `[ref]: path`); autolinks (`<https://…>`); HTML anchor tags in markdown body; configurable filter list for external schemes beyond `://`; distinguishing markdown-link edges from wikilink edges at query time (the diagnostic layer keeps source-syntax awareness, the edge layer deliberately doesn't); rel-type-union grammar (`MATCH ... [:mentions|links]->`) — that's a separate Cypher-surface concern, same as for the embeds split.
