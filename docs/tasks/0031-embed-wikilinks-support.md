---
id: 0031
title: Embed wikilinks (`![[X]]`) as graph edges
status: todo
priority: 2
created: 2026-05-17
updated: 2026-05-17
tags: [parser, edges, obsidian, body]
depends_on: [0029]
phase: parser
---

## Goal

[0029](0029-wikilinks-support.md) shipped body and frontmatter `[[X]]` parsing but explicitly excluded the embed form `![[X]]` — Obsidian's "render-the-content-here" syntax that transcludes a note, section, or attachment inline. Today fmql sees these as nothing: the negative lookbehind `(?<!!)` in `BODY_WIKILINK_RE` (`packages/fmql/src/fmql/wikilinks.py:25`) drops the match.

Embeds are still references — the note "knows about" the target the same way a `[[X]]` does. For graph queries ("what does this note pull content from?", "what notes embed `Strategy`?") they should be edges, just distinguishable from plain mentions because the *intent* differs.

Add a second edge type, `embeds`, that captures `![[X]]` body occurrences. Resolution rules are identical to wikilinks. Embeds and mentions don't fuse — a note that both links to and embeds the same target produces one of each, so a consumer that cares can tell them apart with `MATCH (a)-[:embeds]->(b)` vs `MATCH (a)-[:mentions]->(b)`.

## Acceptance criteria

- [ ] Body embed parser: `parse_body_embeds(body)` in `wikilinks.py`, regex matching `!\[\[X\]\]` with the same inner pattern as `BODY_WIKILINK_RE`. Alias / `#heading` / `^block` fragments are stripped during resolution exactly as for wikilinks (resolution is to the file).
- [ ] `BODY_WIKILINK_RE` keeps its negative lookbehind so the two parsers stay mutually exclusive — `![[X]]` only produces an `embeds` edge, never both a `mentions` and an `embeds` for the same occurrence.
- [ ] `Workspace` caches `_body_embeds: dict[PacketId, list[WikilinkTarget]]` alongside `_body_wikilinks`. Populated on load, cleared on reload. Public accessor `body_embeds(pid)`.
- [ ] `edges.iter_forward_targets(workspace, pid, field="embeds", ...)` yields resolved embed targets, deduped per call (same machinery as `MENTIONS_FIELD`). A new `EMBEDS_FIELD = "embeds"` constant in `wikilinks.py` mirrors `MENTIONS_FIELD`.
- [ ] `edges.iter_reverse_sources` and `workspace.reverse_index` extended to fuse embed-derived reverse edges, same as the existing wikilink path.
- [ ] Non-packet targets (e.g., `![[Diagram.png]]` — image/attachment, not loaded as a packet): surface as a dangling embed via existing `--diagnose` plumbing. Don't fail load. The current model where workspace.packets only contains markdown packets stays unchanged for this task; attachment loading is a separate concern.
- [ ] `diagnose_field` extended to walk `embeds` alongside `mentions`. Dangling and ambiguous embed targets surface as `WikilinkDiagnostic` entries (reuse the type — the resolution semantics are identical; the diagnostic message should disambiguate "wikilink" vs "embed" so users can find the offending occurrence).
- [ ] Cypher: `MATCH (a)-[:embeds]->(b)` returns embed edges. Composes with `WHERE` / `RETURN`.
- [ ] CLI: `--follow embeds --depth N` traverses embed edges. Existing `--follow mentions` is unchanged (does NOT include embeds).
- [ ] Tests in `packages/fmql/tests/`:
  - Single `![[X]]` produces one `embeds` edge, no `mentions` edge for the same occurrence.
  - A note with both `[[X]]` and `![[X]]` to the same target produces one `mentions` edge AND one `embeds` edge (distinct fields, not deduped against each other).
  - Alias form `![[Note|alias]]`, heading form `![[Note#Section]]`, block form `![[Note^abc123]]` all resolve to the file.
  - Dangling embed to a non-existent packet → diagnostic, no edge.
  - Attachment embed (`![[image.png]]` where `image.png` isn't a workspace packet) → diagnostic, no edge.
  - Ambiguous basename (two `Diagram.md` files in different folders) → deterministic pick + diagnostic, mirroring 0029's wikilink behavior.
  - Cypher `MATCH (a)-[:embeds]->(b)` against an Obsidian-shaped fixture.
  - `--follow embeds` CLI traversal output.
- [ ] README ("Wikilinks (Obsidian compatibility)" section): add an "Embeds" subsection documenting the `embeds` edge type, the parity with `mentions` resolution, and the explicit non-fusion (a `[[X]]` and a `![[X]]` to the same target are two edges of different types).
- [ ] Out-of-scope note in README updated: drop "Embedded wikilinks … are not graph edges in v1"; replace with the `embeds`-edge description.
- [ ] `make format && make lint && make test` clean.

## Notes

### Why not fuse with `mentions`

0029's ADR 0012 introduced "magic-field union semantics" for `mentions` (body wikilinks fused with frontmatter). It's tempting to extend that to embeds — same union, one query. Don't. The semantic difference between "this note links to X" and "this note transcludes X" is the whole point of distinguishing the two forms in the source. A user querying "which notes embed Strategy?" wants embeds specifically; collapsing into `mentions` loses that question. Keep them separate fields; consumers who want the union can `MATCH (a)-[:mentions|embeds]->(b)`.

### Attachments

Obsidian uses `![[image.png]]` as its image syntax (replacing markdown `![alt](path)`). Today fmql's workspace loads only markdown packets, so an attachment embed always resolves to nothing and surfaces as dangling. That's the correct behavior for v1 — it preserves the "edge points to a packet" invariant. If attachment indexing later becomes a thing (separate task), the embed path picks it up for free because resolution already goes through `workspace.packets`.

### Frontmatter `![[X]]`

Not a thing in Obsidian. Frontmatter values don't render, so the embed prefix is meaningless there. Don't parse `![[X]]` in frontmatter — leave it as an opaque string (or, if wholly-wrapped detection is desired later, that's a separate decision). The body-only scope keeps the parser surface tight.

### ADR

Worth an ADR (0013?) capturing the "embeds is its own field, not unioned with mentions" decision and the attachment-as-dangling rationale. Short — one page.

### Out of scope

- Recursive embed expansion (rendering the transcluded content into the embedding note's body for indexing). Not a graph concern.
- Attachment packets — see "Attachments" above.
- Configurable embed edge type (mirroring 0029's deferred `body_link_edge_type` config). Default `embeds`; configuration is a later concern.
- Block / heading reference targeting at sub-file granularity. Resolution stays at the file level, same as 0029.
