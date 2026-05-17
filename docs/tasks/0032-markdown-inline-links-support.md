---
id: 0032
title: Markdown inline links (`[text](path.md)`) as graph edges
status: todo
priority: 2
created: 2026-05-17
updated: 2026-05-17
tags: [parser, edges, markdown, body, frontmatter]
depends_on: [0029]
phase: parser
---

## Goal

[0029](0029-wikilinks-support.md) added Obsidian-shaped `[[X]]` parsing. Plain CommonMark inline links — `[label](path.md)` — are still invisible to fmql. That's a real gap: many vaults mix the two forms, some users prefer markdown-native syntax over wikilinks for tooling-portability reasons, and any note imported from a non-Obsidian source (Logseq, plain-markdown notes, exported docs) uses inline links exclusively.

Add inline-link parsing in the same two places wikilinks land:

1. *Body inline links.* Every `[label](Note.md)` in a body becomes a `mentions` edge — same field as body wikilinks, fused via union semantics (consistent with the magic-field convention introduced by ADR 0012). Image links (`![label](image.png)`), external URLs (anything containing `://`), and anchor-only links (`[x](#heading)`) are excluded.
2. *Frontmatter whole-value inline links.* When a frontmatter property's value is wholly `[label](path.md)` (scalar or list item), create an edge of type `<property_name>` targeting the resolved note — symmetric with the existing whole-value `[[X]]` rule.

This closes the "fmql claims to read a markdown vault but only handles half the link syntax" gap and unblocks any agent or migration tool that needs to walk a non-Obsidian markdown corpus.

## Acceptance criteria

### Parser

- [ ] `parse_body_markdown_links(body)` in a new module `fmql/markdown_links.py` (mirrors the `wikilinks.py` layout): returns a `list[MarkdownLinkTarget]` with `raw` and `target` fields.
- [ ] Body regex matches `[text](url)` with a negative lookbehind for `!` so image syntax is excluded. URL parsing is permissive: anything up to the closing `)` is the target, with whitespace stripped.
- [ ] `match_whole_value_markdown_link(value)` returns a `MarkdownLinkTarget` iff the value is a string wholly `[label](path)` (optionally surrounded by whitespace) — symmetric with `match_whole_value_wikilink`.
- [ ] Filtered out at parse time (no edge, no diagnostic noise):
  - External URLs: target contains `://` (any scheme — `http`, `https`, `mailto`, `ftp`, etc.).
  - Anchor-only: target starts with `#` and has no path component.
  - Empty target.
- [ ] Fragment handling: `#heading` and `?query` suffixes are stripped before resolution. Resolution is to the file, mirroring wikilink behavior.
- [ ] Resolution via `resolve_markdown_link(link, workspace)`: the target is treated as a workspace-relative POSIX path (since markdown inline links *are* path-form by nature, unlike wikilinks which default to basename). `.md` extension is appended if absent. URL-decode percent-escapes (e.g., `%20` → space) before lookup. Returns a `MarkdownLinkResolution` with `target` and `candidates` like the wikilink type.

### Wiring

- [ ] `Workspace` caches `_body_markdown_links` alongside `_body_wikilinks`, populated on load, cleared on reload. Public accessor `body_markdown_links(pid)`.
- [ ] `edges.iter_forward_targets` for `field == MENTIONS_FIELD` yields the union of body-wikilink targets AND body-markdown-link targets, deduped per call. Order: wikilinks first (preserving 0029's emission order), then markdown links not already yielded.
- [ ] `edges.resolve_item` extended: for frontmatter items, check `match_whole_value_wikilink` first (existing), then `match_whole_value_markdown_link` (new), then fall through to the configured resolver. The two whole-value forms are mutually exclusive per item; whichever matches wins, and the resolver isn't called for that item.
- [ ] `workspace.reverse_index` fuses markdown-link-derived sources alongside wikilink + resolver sources, same machinery as 0029.
- [ ] `diagnose_field` walks markdown-link occurrences too. Dangling and ambiguous targets surface via a new `MarkdownLinkDiagnostic` (separate type so users can tell which syntax produced the bad reference — even though they share `mentions`, the source location and form differ).

### Query / CLI

- [ ] `MATCH (a)-[:mentions]->(b)` returns both wikilink-derived AND markdown-link-derived body edges (fused). Property-typed frontmatter edges (`related`, etc.) also include markdown-link items.
- [ ] `--follow mentions --depth N` traverses the union.
- [ ] No new CLI flag or field name; the union is transparent.

### Tests

- [ ] In `packages/fmql/tests/`:
  - Single body `[label](Note.md)` produces a `mentions` edge.
  - Multiple links in one body, including duplicates → one edge per distinct target.
  - Image syntax `![label](image.png)` produces no edge.
  - External URL `[anthropic](https://anthropic.com)` produces no edge, no diagnostic.
  - Anchor-only `[top](#heading)` produces no edge, no diagnostic.
  - Fragment stripping: `[s](Note.md#section)` and `[s](Note.md?x=1)` both resolve to `Note.md`.
  - Percent-encoded path: `[s](My%20Note.md)` resolves to `My Note.md`.
  - Path without `.md`: `[s](Note)` resolves to `Note.md`.
  - Dangling: `[s](DoesNotExist.md)` → no edge, `MarkdownLinkDiagnostic` surfaced.
  - Coexistence with wikilinks: a body containing both `[[X]]` and `[x](X.md)` to the same target → one `mentions` edge (deduped); to different targets → two edges.
  - Frontmatter whole-value form: `related: ["[Strategy](Strategy.md)"]` produces a `related` edge to `Strategy.md`.
  - Frontmatter mixed list `related: ["[[A]]", "[b](B.md)", "C"]` produces edges for A, B, and C (where C goes through the resolver path).
  - Mutual exclusion: an item that is wholly `[[X]]` doesn't also try the markdown-link parser; an item that is wholly `[x](X.md)` doesn't fall through to the resolver.
  - Cypher `MATCH (a)-[:mentions]->(b)` returns the union against an Obsidian-shaped fixture extended with at least one inline-link example.
  - `--follow mentions` CLI traversal includes markdown-link edges.

### Docs

- [ ] README: extend the "Wikilinks (Obsidian compatibility)" section (or rename it) with a "Markdown inline links" subsection covering both body and frontmatter forms, the `://` / `#`-only / image exclusions, and the fragment + `.md`-optional resolution rule. Note the `mentions` union explicitly and link to ADR (see below).
- [ ] ADR 0013 (or next available): "Markdown inline links fuse with wikilinks under `mentions`." Captures the union choice over an alternative `links` field, the rationale (Obsidian-vault parity isn't the only target; semantic intent of `[[X]]` and `[x](X.md)` is the same), and the consequence that consumers can't distinguish the two syntaxes at query time without re-parsing.
- [ ] `make format && make lint && make test` clean.

## Notes

### Why fuse `mentions` instead of a separate `links` field

Both forms express the same intent: "this note references that note." The syntactic difference is provenance, not semantics. Forcing consumers to write `MATCH ... [:mentions|links]->` to find all references would be friction without payoff for the common case ("what does this note refer to?"). Users who care about the original syntax can re-parse the body — that information is in the source, not lost.

Contrast with embeds ([0031](0031-embed-wikilinks-support.md)): there the semantic intent *does* differ ("links to" vs "transcludes"), which is why embeds get their own field.

### Why frontmatter symmetry

Frontmatter `[[X]]` whole-value detection (0029) and frontmatter `[label](path)` whole-value detection should behave the same way: bypass the resolver, create an edge typed by the property name. Otherwise users get a confusing asymmetry where one form works in frontmatter and the other doesn't, even though both are unambiguous link expressions.

### Parser scope

CommonMark allows nested brackets, escaped parens, angle-bracketed URLs (`[s](<path with spaces>)`), and reference-style links (`[s][ref]` + `[ref]: path`). The first iteration handles the 80% case: balanced `[...]`, balanced `(...)`, no nesting, no angle brackets, no reference style. Document the limitation in the README; extend in a follow-up if real vaults trip on it.

### Reference-style links

Out of scope. They're rare in practice in vault-shaped markdown and need two-pass parsing (collect definitions, then resolve references). Revisit if a real workspace needs them.

### Autolinks

`<https://example.com>` and `<note@example.com>` — out of scope. They're external URLs by definition; the `://` filter would drop them anyway.

### URL-decoding choice

Markdown inline links commonly percent-encode spaces (`My%20Note.md`) because some markdown editors require URL-safe characters. fmql decodes before resolution so the user-visible filename `My Note.md` matches without extra ceremony. Document this; don't try to also decode inside wikilinks (Obsidian doesn't percent-encode them).

### Out of scope

- Reference-style links (`[text][ref]` + `[ref]: path`).
- Autolinks (`<https://...>`).
- HTML anchor tags in markdown body (`<a href="X.md">`). If a vault has them, it's gone past markdown into HTML and is a different problem.
- Configurable filter list for which schemes count as "external." `://` is sufficient.
- Distinguishing markdown-link edges from wikilink edges at query time. See ADR.
