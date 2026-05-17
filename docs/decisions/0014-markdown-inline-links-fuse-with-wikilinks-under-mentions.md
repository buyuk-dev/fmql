---
id: 0014
title: Markdown inline links (`[label](path.md)`) fuse with wikilinks under `mentions`
status: accepted
date: 2026-05-17
context_task: 0032
superseded_in_part_by: 0015
---

> **Note:** The resolution rule in section 2 ("Path-form resolution only — no basename fallback") has been superseded by ADR [0015](0015-source-relative-markdown-link-resolution.md). The workspace-rooted membership check it specified resolves no real-world markdown link correctly when the source file isn't at the workspace root; ADR 0015 replaces it with source-relative resolution + leading-`/` workspace-root. The other sections (union with `mentions`, separate `MarkdownLinkDiagnostic`, percent-decoding) still stand.

## Context

Task [0032](../tasks/0032-markdown-inline-links-support.md) adds CommonMark inline-link parsing — `[label](path.md)` — as a third edge source alongside body wikilinks (task [0029](../tasks/0029-wikilinks-support.md), ADR [0012](0012-wikilinks-as-per-item-dispatch.md)) and body embeds (task [0031](../tasks/0031-embed-wikilinks-support.md), ADR [0013](0013-embeds-as-own-field.md)).

Two design questions for this task — both echoing the question ADR 0013 already answered for embeds, but with opposite answers:

1. **Edge-type shape.** Does `[label](path.md)` widen `mentions` (one edge type, body of `[[X]]` ∪ `[x](X.md)`)? Or does it become a separate edge type (`links`) sitting alongside?
2. **Resolution rules.** Wikilinks default to basename lookup (`workspace.index_by_stem()` with alphabetical tiebreak), falling back to path-form when the target contains `/`. Markdown inline links use path-form by syntax (the `[label](path)` shape *is* a path). Do they share resolution code, or does each get its own resolver?

## Decision

### 1. Body inline-link edges fuse with wikilinks under `mentions`

`[label](path.md)` body occurrences produce `mentions` edges, unioned with `[[X]]`-derived edges under the same field name. A note containing both `[[X]]` and `[x](X.md)` to the same target produces *one* `mentions` edge (per-call dedup via the existing `seen` set in `iter_forward_targets`). Pointing at *different* targets produces two distinct edges, one per syntax.

Implementation:

- New module `fmql/markdown_links.py` (parallel to `wikilinks.py`): `MarkdownLinkTarget(raw, target)`, `MarkdownLinkResolution(target, candidates)`, `parse_body_markdown_links(body)`, `match_whole_value_markdown_link(value)`, `resolve_markdown_link(link, workspace)`. Two regexes: `BODY_INLINE_LINK_RE` with `(?<!!)` negative lookbehind to exclude images, and `WHOLE_VALUE_INLINE_LINK_RE` anchored at both ends.
- `Workspace._body_markdown_links` cache populated in `_scan` (one extra regex pass per file at load — kept separate from `parse_body_links` because the regex shapes differ enough that a unified pass would be more complex than worth it), cleared in `rescan`, exposed via `body_markdown_links(pid)`.
- `edges.iter_body_markdown_link_targets(workspace, pid)` mirrors `iter_body_wikilink_targets`. The previously-parallel `if field == MENTIONS_FIELD / elif EMBEDS_FIELD` branches in `iter_forward_targets` and `Workspace.reverse_index` collapsed into a single dict-driven dispatch — `_BODY_TARGET_ITERATORS_BY_FIELD` maps each field to the tuple of body-source iterators that contribute to it (`MENTIONS_FIELD → (wikilink, markdown-link)`, `EMBEDS_FIELD → (embed,)`), surfaced via `iter_body_targets_for_field`. The shared `seen` set in `iter_forward_targets` still collapses cross-syntax duplicates into one edge. `edges.resolve_item` gains a `match_whole_value_markdown_link` check after the existing `match_whole_value_wikilink` check — the three paths (wikilink whole-value, markdown-link whole-value, resolver fallback) are mutually exclusive per item.

### 2. Path-form resolution only — no basename fallback

`resolve_markdown_link` is a direct `workspace.packets` membership check. The target is normalized once at parse time: `urllib.parse.unquote` for percent escapes, `#…` / `?…` stripped, `.md` appended if absent. No basename-stem lookup, no alphabetical tiebreak. The shape `[label](path)` is *unambiguously* path-form — there's no syntactic ambiguity to resolve, unlike wikilinks where `[[Strategy]]` could mean either a basename or a path.

Consequence: if a vault has both `Strategy.md` (top-level) and `alt/Strategy.md`, `[[Strategy]]` is ambiguous and surfaces a diagnostic; `[s](Strategy.md)` is *not* ambiguous and resolves directly to the top-level packet. This matches author intent — someone who wrote a path expected that path.

### 3. Separate `MarkdownLinkDiagnostic` type (not a reuse of `WikilinkDiagnostic`)

Even though both edge sources fuse at the edge layer, the *source syntax* differs at the diagnostic layer. Users grep their own files to find the bad reference, and `[x](Bad.md)` is not the same string to grep for as `[[Bad]]`. A dedicated `MarkdownLinkDiagnostic(kind, source, field, raw, candidates)` keeps the format-warning code straightforward (it renders `link […]({raw})` for the user to grep on), and the `diagnose_markdown_links(workspace, fields)` function mirrors `diagnose_wikilinks` exactly in structure.

The contrast with ADR 0013: embeds reused `WikilinkDiagnostic` (the diagnostic shape is identical, the source syntax is *almost* identical — `![[X]]` vs. `[[X]]` differ by one character). Markdown links differ more substantially in source syntax, and the union-at-edge-layer means the field name (`mentions`) no longer disambiguates which source produced the diagnostic — the separate type makes that explicit.

### 4. URL-decode percent escapes for markdown links only

`urllib.parse.unquote` is called inside `_normalize_target` *before* the `.md` extension is appended, so `[note](My%20Note.md)` resolves to a packet at `My Note.md` (with a literal space). Wikilinks are NOT percent-decoded — Obsidian doesn't encode them, and decoding would change the behavior of `[[My%20Note]]` (which an Obsidian user wrote literally, expecting it to look for a packet named `My%20Note`).

## Rationale

### Why fuse with `mentions` (when embeds didn't)

The structural symmetry with embeds is real, but the *semantic* answer is different. `[[Strategy]]` and `[x](Strategy.md)` mean the same thing: "this note refers to Strategy." `[[Strategy]]` and `![[Strategy]]` mean different things: "links to" vs. "transcludes." Per ADR 0013's own framing: "the right axis for union is meaning, not surface co-occurrence."

A user asking "what does this note refer to?" — the common question — gets the right answer from `MATCH (a)-[:mentions]->(b)` only if both syntaxes union. Forcing them to write `MATCH ... [:mentions|links]->` (which fmql's grammar doesn't even support today; see ADR 0013's note on rel-type-union) would be friction without payoff.

A user who cares about the original syntax — perhaps a migration tool converting wikilinks to inline links, or a stylesheet preferring one form — can re-parse the body. That information is in the source, not lost.

Two paths were on the table:

1. **Separate `links` field.** Two edge types, two `MATCH` queries to ask "any reference," same shape as embeds. *Rejected.* The embed/mention semantic distinction doesn't exist here, so the friction has no payoff. Consumers re-parse for syntax distinction.
2. **Union under `mentions`.** Cross-syntax dedup via the existing `seen` set, no new query surface, the broader question is one query. *Accepted.* The diagnostic-level distinction (separate dataclass) preserves source-syntax awareness for the one place it actually matters — telling the user *which form* they need to grep their files for.

### Why path-form resolution only

Three options for `[label](Strategy)` (no slash, no `.md`):

1. **Basename-stem lookup like wikilinks** (`workspace.index_by_stem()["Strategy"]` → alphabetical tiebreak across `Strategy.md` and `alt/Strategy.md`). *Rejected.* Markdown convention is path-form. Authors who write `[s](Strategy)` mean "look at the file named Strategy in this directory," not "find any file whose basename is Strategy." The wikilink convention (basename lookup) exists because Obsidian is its own thing; CommonMark inline links are not Obsidian.
2. **Direct path lookup with `.md` appended.** `Strategy` becomes `Strategy.md` → direct `workspace.packets` check. *Accepted.* Unambiguous, fast, and matches author intent.
3. **Try both forms** (path first, then basename fallback). *Rejected.* "Try multiple things, hope one works" is the worst kind of resolution — when it fails, the user can't tell why; when it succeeds, the user can't predict which path it took. Pick one rule and document it.

The wikilink resolution's complexity (basename lookup + alphabetical tiebreak + diagnostic on ambiguity) exists *because* wikilink syntax is ambiguous. Inline-link syntax isn't ambiguous, so it doesn't need the complexity.

### Why a new module, not extending `wikilinks.py`

`wikilinks.py` is the home for the `[[...]]` syntax family — wikilinks and embeds share its regex pattern (`_INNER`), its `WikilinkTarget` shape, and its `_normalize_target` helper. Markdown inline links share *none* of these: different syntax, different normalization (percent-decoding, `.md` append, fragment + query strip), different resolution (path-only). Putting them in `wikilinks.py` would require either renaming the module ("links.py"?) or introducing a `wikilinks.py` that no longer has anything to do with the `[[X]]` syntax it's named after. Splitting them keeps each module a coherent piece of the parser.

The `edges.py` and `workspace.py` layers do consume both and union them — those are the right places for the cross-syntax integration.

### Why decode percent escapes for markdown links only

Markdown editors commonly require URL-safe characters in inline-link targets — VS Code's markdown preview, GitHub's renderer, Jekyll, and so on all encode spaces as `%20`. A user with a vault containing `My Note.md` would write `[note](My%20Note.md)` in any of these tools. Decoding before resolution is the natural thing.

Obsidian wikilinks aren't subject to this convention; Obsidian writes `[[My Note]]` literally and parses it literally. Decoding wikilinks would be a behavior change no user asked for, and would break vaults where `%` appears as a literal character.

The decoding cost is one `urllib.parse.unquote` call per body link at parse time. Negligible.

### Why a separate diagnostic type when wikilinks reused theirs

`MarkdownLinkDiagnostic` has the exact same field shape as `WikilinkDiagnostic` (`kind, source, field, raw, candidates`). The temptation to reuse the dataclass is real. Rejected because:

- The format-warning function would need a three-way switch (`field == EMBEDS_FIELD` → `embed ![[X]]`, `field == MENTIONS_FIELD` AND raw-shape-is-bracket-paren → `link [x](X.md)`, else → `wikilink [[X]]`). That heuristic is fragile: a raw like `Ghost` could plausibly be either syntax; the field name no longer disambiguates because `mentions` now contains both.
- A separate type makes the dispatch cheap and explicit at every layer (`if isinstance(d, WikilinkDiagnostic): … elif isinstance(d, MarkdownLinkDiagnostic): …`). The user-visible warning labels stay simple (`wikilink [[X]]` / `link [...](X)`) and the formatter doesn't need to inspect the raw shape.
- The task spec explicitly calls for the separation ("separate type so users can tell which syntax produced the bad reference").

The diagnostic-emission channel is shared (`emit_resolver_warnings` walks both types via separate calls to `diagnose_wikilinks` and `diagnose_markdown_links`), so the `--diagnose` user experience is unchanged: one stderr stream, two kinds of warning line.

## Consequences

- **`mentions` widens.** A workspace with `--follow mentions` traversal now picks up markdown-link-derived targets as well as wikilink-derived ones. Existing vaults that never had `[label](path.md)` see no change. Vaults that mixed the two syntaxes get more complete results.

- **Cross-syntax dedup is automatic.** The `seen` set in `iter_forward_targets` and the `_add` dedup in `reverse_index` already handle wikilink + markdown-link to the same target. Pinned by `tests/test_traversal_markdown_links.py::test_follow_mentions_dedup_across_syntaxes`.

- **Consumers can't distinguish source syntax at query time.** `MATCH (a)-[:mentions]->(b)` returns both wikilink- and markdown-link-derived edges with no provenance attached. A consumer who needs to know which syntax produced an edge re-parses the body. (The diagnostic channel preserves the distinction; the edge channel does not.)

- **Path-form resolution is strict.** `[s](Strategy)` resolves to `Strategy.md` at the workspace root, *not* `alt/Strategy.md` (which has the same basename). If the user wanted `alt/Strategy.md`, they'd write `[s](alt/Strategy.md)`. No alphabetical tiebreak, no ambiguity diagnostic — the resolution is either-it-exists-or-it-doesn't.

- **Percent-decoding is markdown-link-only.** `[[My%20Note]]` and `[note](My%20Note.md)` resolve to different things: the former (wikilink) looks for a packet whose basename is literally `My%20Note`, the latter (markdown link) looks for `My Note.md`. Documented in the README so users with mixed-syntax vaults aren't surprised.

- **External URLs, anchor-only links, and image syntax are silently filtered at parse time.** No edge, no diagnostic noise. The `://` heuristic catches `http://`, `https://`, `ftp://`, etc.; URI schemes without `://` (like `mailto:foo@bar.com`) fall through to path resolution and become danglers — acceptable v1 trade-off per task notes ("`://` is sufficient").

- **No new CLI flags, no new AST nodes.** The Cypher MATCH and `--follow` surfaces are field-name agnostic; widening `mentions` is invisible at the query layer. The `--diagnose` path emits two warning streams (wikilink + markdown-link); both already piggyback on the existing channel.

- **`diagnose_field` short-circuits two link-shapes now.** Frontmatter items wholly matching `[[X]]` or `[label](path)` are skipped in the resolver-mismatch counter (previously only `[[X]]` was skipped). Without this, `related: ["[a](A.md)"]` would fire a false-positive resolver warning. One additional `if … continue` line in `diagnose_field`.

## Alternatives considered

- **Separate `links` edge type** (parallel to embeds). Rejected — the embed/mention semantic distinction doesn't exist here. See "Why fuse with mentions" above.
- **Basename-stem fallback for `[s](Strategy)` (no slash)** — try both path-form and stem-form. Rejected — markdown convention is path-form; "try multiple things and hope" is bad resolution.
- **Reuse `WikilinkDiagnostic`** with a heuristic in the formatter. Rejected — fragile dispatch and the spec calls for separation.
- **Single combined parser** for `[[X]]` and `[label](path)` in one module. Rejected — different syntax, different normalization, different resolution; coherence wins.
- **Configurable per-vault behavior** (e.g., `WORKSPACE.md fmql.markdown_link_edge_type: links` to opt out of the union). Rejected for v1 — no evidence anyone wants to split. If they do, the future `body_link_edge_type` config (deferred from ADR 0012) absorbs it.
- **Decode percent escapes in wikilinks too.** Rejected — Obsidian doesn't encode them; decoding would silently change semantics for any wikilink containing `%`.
- **Reference-style links** (`[s][ref]` + `[ref]: path`). Rejected — out of scope per task; needs two-pass parsing.
- **Autolinks** (`<https://…>`). Rejected — out of scope; the `://` filter would drop them anyway.
- **HTML anchor tags** (`<a href="X.md">`). Rejected — past markdown into HTML; different problem.
- **Configurable external-URL filter** beyond `://`. Rejected — `://` is sufficient per task; configurable filtering before evidence of need is over-design.
