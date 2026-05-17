---
id: 0013
title: Embed wikilinks (`![[X]]`) as a sibling edge type, not unioned with mentions
status: accepted
date: 2026-05-17
context_task: 0031
---

## Context

Task [0031](../tasks/0031-embed-wikilinks-support.md) adds Obsidian's `![[X]]` embed syntax — the "transclude-the-content-here" form — as a graph edge. Task [0029](../tasks/0029-wikilinks-support.md) and ADR [0012](0012-wikilinks-as-per-item-dispatch.md) shipped plain `[[X]]` body parsing as the `mentions` edge type, deliberately deferring embeds via a negative-lookbehind on `BODY_WIKILINK_RE`.

The two semantic questions for this task:

1. **Edge-type shape.** Does `![[X]]` widen `mentions` (one edge type, body of `[[X]]` ∪ `![[X]]`)? Or does it become a separate edge type (`embeds`) sitting alongside?
2. **Attachment resolution.** `![[image.png]]` is Obsidian's image syntax — it points at a non-markdown file. fmql's workspace today only loads markdown packets (`workspace.packets` is `dict[PacketId, Packet]` where every value is a parsed markdown file). How should embeds whose target is not a packet be modelled?

## Decision

### 1. Embeds is its own field name (`embeds`), not unioned with mentions

`![[X]]` body occurrences produce edges of type `embeds`, parallel to `mentions`. The two are deliberately *not* fused. A note containing both `[[X]]` and `![[X]]` to the same target produces two edges: one `mentions` and one `embeds`. Per-call dedup keeps each edge type single-source, but the two edge types do not collapse into one.

Implementation mirrors the mentions plumbing one-to-one:

- `EMBEDS_FIELD = "embeds"` and `BODY_EMBED_RE = re.compile(rf"!\[\[{_INNER}\]\]")` next to their `MENTIONS_FIELD` / `BODY_WIKILINK_RE` siblings in `wikilinks.py`. Same inner pattern, identical resolution rules.
- `parse_body_embeds(body)` is the structural twin of `parse_body_wikilinks(body)`. The negative-lookbehind on `BODY_WIKILINK_RE` and the required `!` prefix on `BODY_EMBED_RE` keep the two parsers mutually exclusive — an occurrence is exactly one of the two, never both.
- `Workspace._body_embeds` cache populated in `_scan`, cleared in `rescan`, exposed via `body_embeds(pid)`.
- `edges.iter_forward_targets(workspace, pid, field, resolver)` adds an `elif field == EMBEDS_FIELD` branch alongside the `if field == MENTIONS_FIELD` branch.
- `Workspace.reverse_index` adds the same elif.
- `diagnose_wikilinks` adds the same elif. `format_wikilink_warning` switches the human label by field — `embed ![[X]]` for `field == EMBEDS_FIELD`, `wikilink [[X]]` otherwise — using the existing `WikilinkDiagnostic` dataclass (no new discriminator: the field name already disambiguates).

Consumers wanting the broader "any reference" question run two queries (`-[:mentions]->` and `-[:embeds]->`) and union client-side. fmql's grammar does not currently support rel-type unions (`-[:a|b]->`); adding that is a separate Cypher-surface concern, not part of this task. No new AST surface, no new field-name convention, no new CLI flag.

### 2. Attachment embeds surface as dangling, with a `--diagnose` warning

`![[image.png]]` and other attachment embeds resolve to nothing today, because `workspace.packets` contains only markdown packets. They surface as `WikilinkDiagnostic("unresolved", source, "embeds", "image.png", ())` via the existing `--diagnose` plumbing — same path as a dangling note embed — and no edge is created. The load does not fail.

This preserves the engine's "an edge points to a packet" invariant. When (or if) attachment loading lands as a separate workstream, attachment embeds will pick up resolution for free, because resolution already routes through `workspace.packets` membership.

## Rationale

### Why not union with `mentions`

The structural temptation is real: `mentions` already does a magic-field union (body wikilinks ∪ frontmatter `mentions:` items, with dedup) per ADR 0012, and `![[X]]` is "just another body reference." Why not widen `mentions` to include it?

Because the *meaning* differs. `[[Strategy]]` is "this note links to Strategy." `![[Strategy]]` is "this note transcludes Strategy's content here." A user asking "which notes embed Strategy?" — typically because they want to find every place Strategy's content will render duplicated, or every consumer that breaks if Strategy moves — gets a wrong answer if `embeds` collapses into `mentions`. They have no way to filter back out the plain-mention noise from the source `![[X]]` occurrences.

Two paths were on the table:

1. **Union under `mentions`.** Drop the negative lookbehind on `BODY_WIKILINK_RE`, treat `![[X]]` as a `mentions` edge. Cheap; one regex change. *Rejected.* Destroys the embed/mention distinction at the engine layer; the user has no way to recover it because the source occurrence type is lost the moment it's edge-ified.
2. **Separate `embeds` field.** Two regexes, two caches, two branches, one ADR. *Accepted.* Each edge type stays a clean question; the union question is two queries on the user side until rel-type-union grammar lands as a separate Cypher-surface task.

The mentions-magic-field framing in ADR 0012 is still right for *body+frontmatter union under one type name* (a user with `mentions: [...]` and body `[[]]` to the same target legitimately gets one edge). The lesson here is that "union" is the right design when the underlying syntactic forms are *equivalent* (frontmatter `[[X]]` and body `[[X]]` are both "X is mentioned"). They're not equivalent for embed vs. mention — different syntax, different intent. The right axis for union is meaning, not surface co-occurrence.

### Why no fusion even with per-call dedup

The dedup `set` in `iter_forward_targets` already collapses duplicate edges *of the same type*. A separate edge-type approach makes that dedup work the way users expect: `[[X]]` and `![[X]]` to the same target produce two edges of different types (no dedup across types), and `[[X]]` twice in the same body produces one (dedup within type). The "two edges of different types" outcome is the pinned behavior — `tests/test_traversal_wikilinks.py::test_mentions_and_embeds_are_distinct_edges` and `tests/test_traversal_wikilinks.py::test_cypher_match_embeds_and_mentions_both_fire_for_mixed_ref`.

### Why attachments-as-dangling, not "preload attachments"

Three options for the attachment case:

1. **Preload attachments as packets** (with empty bodies, paths-as-ids). Embeds-to-attachments would resolve. *Rejected for this task.* Changes the meaning of `workspace.packets` (now mixed markdown + non-markdown) and forces every consumer that iterates packets to either filter or accept the new shape. Out of scope per task notes; correctly framed as a separate workstream.
2. **Raise on attachment embed.** *Rejected.* Vaults legitimately have hundreds of `![[image.png]]` references; failing the load is hostile.
3. **Surface as dangling.** *Accepted.* Matches how dangling-note embeds already behave (`![[NoSuchNote]]` → no edge + `--diagnose` warning). Consistent for the user: any unresolved embed produces the same diagnostic shape, with the source packet and raw link text. The user can grep their vault for `![[image.png]]` and see the same diagnostic surface they'd see for `[[image.png]]`, with no new mental model.

### Why no `WikilinkDiagnostic` discriminator field

`WikilinkDiagnostic` already carries `field`. For wikilink diagnostics on the `mentions` field, the user-facing message says `wikilink [[X]]`; for embed diagnostics on the `embeds` field, it says `embed ![[X]]`. The discriminator is the field name — adding a `kind` enum (`"wikilink" | "embed"`) on top would carry the same information twice. Task spec direction: "reuse the type." A new attribute is over-modelling — the message-formatter takes a one-line branch and the dataclass stays unchanged.

The slight asymmetry is the `field == EMBEDS_FIELD` check in `format_wikilink_warning`. If a future user introduces frontmatter `embeds: ["[[X]]"]` (treating embeds as a frontmatter-typed property — not parsed via `![[X]]`), the diagnostic for a dangling whole-value `[[X]]` in that property will still say `embed ![[X]]` because the field is `embeds`. That's slightly inaccurate — the source occurrence is `[[X]]`, not `![[X]]` — but it's a rare edge case and the user can recover by inspecting the source. The alternative (carry the source syntax in the dataclass) costs more than it earns.

### Why not parse `![[X]]` in frontmatter

Obsidian does not render frontmatter values; the `!` prefix has no meaning there. Parsing `![[X]]` in frontmatter would create an edge with no user-facing semantic justification — it would be an fmql-specific convention with no Obsidian parallel. Leave it as an opaque string; if a future user wants frontmatter `embeds: ["[[X]]"]` to produce embed edges, the wholly-wrapped `[[X]]` path already handles that case (frontmatter `embeds:` field reads through the same wikilink dispatch as any other field).

## Consequences

- **`embeds` is a reserved field name in the engine's vocabulary**, parallel to `mentions`. Users with a frontmatter `embeds: [...]` property get *both* their resolver/wikilink-derived edges AND any body-`![[X]]` edges, deduped within type. The future `body_link_edge_type` config (deferred from ADR 0012) extends naturally to a `body_embed_edge_type` if a user wants to rename either field.

- **The two body parsers are mutually exclusive by construction.** `BODY_WIKILINK_RE` keeps its `(?<!!)` lookbehind; `BODY_EMBED_RE` requires the literal `!`. An occurrence produces exactly one parsed link. Pinned by `tests/test_wikilinks.py::test_body_parsers_are_mutually_exclusive`.

- **`--follow mentions` does not traverse embeds, and vice versa.** Pinned by `tests/test_traversal_wikilinks.py::test_embeds_do_not_leak_into_mentions` and the inverse. Querying "any reference" requires two separate queries today; rel-type-union grammar (`MATCH (a)-[:mentions|embeds]->(b)`) is a separate Cypher-surface concern.

- **Attachment embeds surface as dangling diagnostics.** No edge is created and the load does not fail. When attachment indexing later lands, the embed path picks up resolution for free through the existing `workspace.packets` lookup.

- **No new CLI flags or AST nodes.** Cypher MATCH and `--follow` are field-name agnostic; adding `EMBEDS_FIELD` to `iter_forward_targets` is the only plumbing needed for the query surface. The `--diagnose` path already emits `WikilinkDiagnostic` lines; embeds piggyback on the same channel with a per-field label switch in `format_wikilink_warning`.

- **`diagnose_field` short-circuit is unchanged.** Frontmatter `[[X]]` items are still skipped (wikilink path claims them); the embed path is body-only, so `diagnose_field` doesn't need to know about embeds at all.

## Alternatives considered

- **Union under `mentions`** (drop the negative lookbehind). Rejected — collapses the embed/mention distinction with no recovery path for the consumer.
- **Configurable per-vault behavior** (e.g., `WORKSPACE.md fmql.embed_edge_type: <name>` or a flag to union). Rejected for v1 — adds configuration before there's evidence anyone wants to rename. The default `embeds` is fine; if it turns out users do want renaming, the future `body_link_edge_type` story (already deferred from ADR 0012) absorbs it.
- **Preload attachments as packets** so attachment embeds resolve. Rejected for this task — out of scope, changes the meaning of `workspace.packets`, and the embed path picks up attachments for free once that workstream lands.
- **Add a `WikilinkDiagnostic` discriminator** for wikilink-vs-embed. Rejected — `field` already encodes the answer; an enum on top would be a parallel-channel-of-the-same-information.
- **Parse `![[X]]` in frontmatter values.** Rejected — Obsidian doesn't render frontmatter, so the prefix has no semantic justification there. The wholly-wrapped `[[X]]` path already handles whatever-field-name users care to put `[[X]]` into.
- **Block / heading reference targeting at sub-file granularity** for embeds (`![[Note#Section]]` → edge to a section, not the file). Rejected per task — resolution stays at the file level, mirroring how wikilinks already work. Sub-file granularity is a separate workstream for both edge types.
