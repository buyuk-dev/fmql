---
id: 0036
title: Skip code spans and code blocks when parsing body links
status: open
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [parser, body, wikilinks, markdown, links, commonmark]
depends_on: [0029, 0031, 0032]
phase: parser
---

## Goal

Body link parsers (wikilinks `[[X]]`, embeds `![[X]]`, markdown inline links `[label](path)`) currently match anywhere in a packet body via flat regex. That includes inside inline code spans, fenced code blocks, and indented code blocks — exactly the places where authors put *literal* link tokens to discuss the syntax itself.

Real-world impact, observed on a 200-file vault:

- Notes like `business/notes/obsidian-roadmap-overview.md` and `business/notes/fmql_brainstorming_session.md` discuss the wikilink feature as a concept. They write `[[wikilinks]]`, `[[refs]]`, `[[file#^id]]` as syntax examples — fmql parses these as real wikilink mentions, gets dangling edges, and surfaces them as warnings. The author has to choose between:
  1. Backslash-escape every example (`[\[wikilinks]]`) — works, but is fmql-specific noise the rest of the markdown ecosystem doesn't need.
  2. Drop the example references — loses pedagogical value.
  3. Accept the noise in `--diagnose` output — undermines the "warnings are signal" property task 0035 just built.

The semantically right markdown convention is inline code: `` `[[wikilinks]]` `` says "this is a literal token, not a link." Every CommonMark renderer treats code spans as opaque. fmql should too.

This task makes the three body link parsers CommonMark-aware enough to skip code spans, fenced code blocks, and indented code blocks. After this lands, authors discussing link syntax can use the same inline-code idiom they'd use anywhere else, with no escape ceremony.

## Acceptance criteria

### Parsing scope

- [ ] Body link parsers skip matches inside any of:
  - **Inline code spans**: `` `text` ``, with arbitrary backtick run lengths (`` `` text `` ``, `` ``` text ``` ``, etc.). Per CommonMark, the closing run must match the opening run length, and a code span never spans a blank line.
  - **Fenced code blocks**: ` ``` … ``` ` and `~~~ … ~~~` (with optional info string). The fence delimiter (3+ backticks or tildes) and column alignment follow CommonMark §4.5.
  - **Indented code blocks**: lines prefixed by 4+ spaces or a tab, when not interrupting a paragraph. CommonMark §4.4.
- [ ] Applies to all three body parsers: `parse_body_wikilinks`, `parse_body_embeds`, `parse_body_markdown_links` (and the unified `parse_body_links` pass).
- [ ] Frontmatter parsing is unaffected — YAML scalars don't have markdown code spans. The whole-value matchers (`match_whole_value_wikilink`, `match_whole_value_markdown_link`) keep their current semantics.

### Implementation approach

- [ ] Pre-process the body once per file: identify code-span / code-block regions and produce a "masked" view where those regions are replaced with whitespace of equal length (preserving source positions for any future column-based diagnostics). The existing link regexes then run unchanged against the masked body.
- [ ] Alternative considered in the ADR: pull in a CommonMark parser library. Rejected for v1 — the masking approach is ~50 lines, has no external dependency, and covers the three constructs that matter today. Revisit if reference-style links or autolinks need to land (those need richer CommonMark structure).
- [ ] One pass over the body produces the mask; both the wikilink and markdown-link parsers operate on the masked view via the same `parse_body_links` entry point that already exists.

### Behavior change

- [ ] Documented in the ADR: any vault that *currently* gets edges from `[[X]]` / `[label](X.md)` occurring inside code spans loses those edges. This is the intended change — those tokens are literal syntax discussions, not real references — but it's a behavior change worth calling out for anyone scraping graph output.
- [ ] `--diagnose` warnings for the same occurrences also disappear. The user-visible signal stays consistent: no edge, no warning. The motivating `[[wikilinks]]` / `[[Jane]]` / `[[file#^id]]` warnings on the real vault go away once authors wrap them in inline code (which is what the spec says they should have done all along).

### Tests

- [ ] In `packages/fmql/tests/`:
  - Inline code: `` `[[X]]` `` produces no edge; `` `[link](X.md)` `` produces no edge.
  - Inline code with multi-backtick delimiters: `` `` Use ` and `[[X]]` together `` `` — the inner `` `[[X]]` `` is *not* a separate code span (it's inside the outer double-backtick span), so no edge.
  - Fenced block: triple-backtick block containing `[[X]]` or `[link](X.md)` → no edges. With language tag (` ```python ` etc.) → no edges. With tildes (`~~~`) → no edges.
  - Indented block: 4-space-indented line containing `[[X]]` → no edge. Mixed with paragraph continuation (where CommonMark says it's *not* a code block) → wikilink fires.
  - Real link + code-span example coexist: `Hub.md` containing `see [[Real]] for details, syntax is `[[Example]]`` produces one edge (`Real`), not two.
  - Real link + fenced-block example coexist: similar pattern with fence.
  - Embed inside code: `` `![[X.png]]` `` → no embed edge.
  - Negative: literal-but-not-in-code occurrences still fire. `[[X]]` at start of line still fires.
  - End-to-end (CLI / traversal): an obsidian-vault-shaped fixture with the brainstorming-session pattern (real links + syntax examples in inline code) traverses to only the real targets.

### Docs

- [ ] README: "Wikilinks (Obsidian compatibility)" section gains a "Discussing link syntax in your notes" subsection explaining the inline-code idiom and pointing at the ADR.
- [ ] New ADR (next available): "Body link parsing skips CommonMark code spans and blocks." Captures: why masking over a CommonMark library (scope, dependency-free, ~50 LoC), why all three parsers share the masked-body pre-step (consistency, single source of truth for "is this token a link?"), the behavior change for vaults that previously got false-positive edges from code-span content, why frontmatter is unaffected.
- [ ] `make format && make lint && make test` clean.

## Notes

### Composition with existing ADRs

- ADR 0012 (wikilinks-as-per-item-dispatch) is unaffected — that ADR is about how *frontmatter* items dispatch (wikilink whole-value vs. resolver). Body parsing isn't covered there.
- ADR 0013 (embeds-as-own-field) is unaffected — the embed/mention split stays the same; we're just narrowing what counts as "in the body" for either.
- ADR 0014 (markdown-inline-links-fuse-with-wikilinks-under-mentions) is unaffected — the union semantics stay; the masked body is the input to both contributing parsers.
- ADR 0017 (kind-specific diagnostics) is unaffected — fewer false-positive diagnostics, same kinds.

### Why masking, not full CommonMark AST

The CommonMark spec is large (HTML blocks, link reference definitions, lists with continuation, thematic breaks, setext headers, …). Pulling in `marko` or `markdown-it-py` would add a dependency for one feature. The masking approach handles the three constructs that produce the observed false positives (inline code, fenced blocks, indented blocks) in roughly 50 lines of hand-rolled parsing. If a future task needs reference-style links (out of scope per 0032) or autolinks, that's the right moment to pull in a library — at that point the AST gives you all the constructs for free.

### Why not also strip HTML

CommonMark allows raw HTML inline (`<a href="X.md">link</a>`) and block (`<div>…</div>`). Some vaults use these for non-markdown link styles. fmql's current parser doesn't match `<a href>` syntax at all (the link regex requires `[…](…)` shape), so a wikilink-shaped or markdown-link-shaped substring inside an HTML block *is* currently matched. Stripping HTML blocks too would be the principled extension, but real vaults rarely embed brackets-inside-HTML; defer until evidence accumulates.

### Why this is the right time

Tasks 0029 / 0031 / 0032 / 0034 are done; 0035 makes diagnostics actionable. Authors who get a diagnostic from fmql are now in a position to *act* on it — and the right action for "discussing syntax in a note" is "wrap in inline code," which works in every other markdown tool. Without this task, the right action becomes "backslash-escape one of the brackets," which is fmql-specific noise the rest of the markdown ecosystem doesn't need. Closing the gap now keeps the toolchain idiomatic.

### Out of scope

- HTML inline / block stripping (see above).
- Reference-style link skipping (`[label][ref]` + `[ref]: path` definitions). Out of scope per 0032; would need a CommonMark library at that point anyway.
- Autolinks (`<https://…>`). Currently filtered by the `://` external check.
- Setext heading recognition, list-item continuation, paragraph-break heuristics for indented-code-block detection. The CommonMark spec rules around indented code blocks are nuanced (a 4-space indent only counts as a code block if it doesn't continue a paragraph). v1 should implement the common case correctly and document the corner cases — covering every CommonMark edge case is what pulling in a library is for.
- A CLI flag to disable the masking (e.g., for vaults that *want* the old behavior). No evidence anyone does; add only if a real user asks.
- Backslash-escape recognition (`\[`, `\(`). The masking approach already covers the use case the escape was meant to solve (discussing syntax), via the inline-code idiom. If escapes also need to be respected as a separate mechanism, that's a follow-up; the masking is the primary fix.
