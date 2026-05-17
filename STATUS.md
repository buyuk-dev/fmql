---
session_id: d852543c-d399-4d11-984b-f92064c31650
task_id: '0031'
branch: feature/embed-wikilinks-support
phase: done
started: '2026-05-17T02:48:01Z'
---
Task **0031 — Embed wikilinks (`![[X]]`) as graph edges** finalized.

Branch: `feature/embed-wikilinks-support`. Plan: `~/.claude/plans/get-started-on-task-giggly-phoenix.md`. ADR: [`docs/decisions/0013-embeds-as-own-field.md`](docs/decisions/0013-embeds-as-own-field.md).

## Outcome

- **`packages/fmql/src/fmql/wikilinks.py`** — three regex constants and three parsers built around a shared `_INNER` pattern:
  - `BODY_EMBED_RE = !\[\[…\]\]` — required `!` prefix, mutually exclusive with `BODY_WIKILINK_RE`'s `(?<!!)` lookbehind so an occurrence yields exactly one edge type.
  - `_BODY_LINK_RE = (!?)\[\[…\]\]` — single combined regex used by the workspace-load path.
  - `_collect_links(regex, body)` — shared loop body (one `finditer` + empty-target filter).
  - `parse_body_wikilinks(body)` and `parse_body_embeds(body)` — one-line delegations to `_collect_links` over their respective regexes; public API preserved for tests and downstream callers.
  - `parse_body_links(body) -> (wikilinks, embeds)` — single-pass extraction over `_BODY_LINK_RE`, branching on `group(1)`. Halves load-time regex work without changing the per-parser API.
  - `EMBEDS_FIELD = "embeds"` next to `MENTIONS_FIELD`.

- **`packages/fmql/src/fmql/workspace.py`** — `_body_embeds: dict[PacketId, list[WikilinkTarget]]` cache populated in `_scan` via `parse_body_links` (so the load path makes one regex pass per file across both edge types, not two). Cleared in `rescan`. `body_embeds(pid)` accessor mirrors `body_wikilinks(pid)`. `reverse_index` gains an `elif field == EMBEDS_FIELD` branch that fuses body-embed sources alongside frontmatter-derived sources, parallel to the mentions branch.

- **`packages/fmql/src/fmql/edges.py`** — `iter_body_embed_targets(workspace, pid)` mirrors `iter_body_wikilink_targets`. `iter_forward_targets` gains an `elif field == EMBEDS_FIELD` branch; per-call `seen` set already handles within-type dedup. Module docstring updated to "three edge sources."

- **`packages/fmql/src/fmql/diagnostics.py`** — `diagnose_wikilinks` walks `body_embeds` for `field == EMBEDS_FIELD`. `format_wikilink_warning` switches the human label by field: `embed ![[X]]` when `d.field == EMBEDS_FIELD`, `wikilink [[X]]` otherwise. No `WikilinkDiagnostic` discriminator — the field name disambiguates per ADR 0013 (corner-case acknowledged: a frontmatter `embeds: ["[[X]]"]` whole-value diagnostic would render with the `embed ![[X]]` label even though the source syntax is `[[X]]`; rare enough to live with).

- **ADR 0013 (`docs/decisions/0013-embeds-as-own-field.md`)** — captures (a) the no-fusion decision (embeds is its own field; `[[X]]` ∪ `![[X]]` to the same target produces two edges of different types, not one), (b) attachments-as-dangling (`workspace.packets` is markdown-only; attachment indexing is a separate workstream and embeds-of-attachments will pick up resolution for free once that lands), and (c) the deliberate non-introduction of a `WikilinkDiagnostic` discriminator. Five alternatives considered with explicit rejection rationale.

- **README** (`packages/fmql/README.md`) — wikilinks section restructured: dropped the "Embedded wikilinks … are not graph edges in v1" line; added an "Embeds" subsection covering parity-with-mentions resolution, the explicit non-fusion (two separate edge types, two separate queries until rel-type-union grammar lands as a separate Cypher concern), and the attachment-as-dangling behavior. Documents that frontmatter `![[X]]` is not parsed.

- **Tests (26 new across 4 modules + fixture extension):**
  - `tests/test_wikilinks.py` (+9): regex pinning for `parse_body_embeds` (single, multiple, alias, heading-fragment, block-fragment, path-form, empty-target, plain-wikilink-rejection) and a `test_body_parsers_are_mutually_exclusive` pin.
  - `tests/test_traversal_wikilinks.py` (+7): `follow(embeds)` forward + reverse, dangling drop, the "embeds don't leak into mentions" pin, the "MixedRef yields two distinct edges of different types" pin, Cypher `MATCH (a)-[:embeds]->(b)`, and the matched mentions/embeds-both-fire case.
  - `tests/test_diagnostics_wikilinks.py` (+6): unresolved (ghost note + attachment), ambiguous, mentions-unaffected-by-embeds, label-switching for both `unresolved` and `ambiguous`, and the integration through `emit_resolver_warnings`.
  - `tests/cli/test_query_cmd_wikilinks.py` (+4): CLI `MATCH (a)-[:embeds]->(b)`, `--follow embeds`, `--follow mentions` excludes embeds, `--diagnose` emits embed warnings.
  - `tests/conftest.py`: `obsidian_vault_ws` extended with `Embedder.md` (one of every embed variant — single, alias, heading-fragment, block-fragment, path-form, attachment-as-dangling, dangling note) and `MixedRef.md` (both `[[Strategy]]` and `![[Strategy]]` to pin the "two distinct edges" semantics).

- **Workflow housekeeping:** archived prior STATUS body (task 0029 outcome) to `docs/changelog/0012.md`; flipped task 0031 to `done` with today's date (2026-05-17); added `0031` and `0032` rows to `docs/roadmap.md` Phase: parser.

## Verification

- `make format` — reformatted `diagnostics.py` (line-wrap on the format-string concatenation) on first pass; subsequent runs clean.
- `make lint` — clean first run (ruff + black --check).
- `make test` — `fmql` 707 passed (was 681; +26 from the new embed tests across four modules), `fmql-semantic` 56 passed.

## Notes

- **Cypher rel-type-union grammar doesn't exist yet.** The plan and a first draft of the ADR claimed `MATCH (a)-[:mentions|embeds]->(b)` would compose, but `grammar.lark`'s `rel: "-" "[" ":" IDENT star_spec? "]" "->"` only accepts a single `IDENT`. Caught in self-review before commit; corrected the ADR, README, and STATUS to describe the union question as "two queries unioned client-side until rel-type-union grammar lands as a separate Cypher-surface concern." Worth a follow-up task — this is the obvious next thing a user reaches for once two parallel edge types exist.

- **Single-pass scan beats two parsers at load.** First cut had `_scan` calling `parse_body_wikilinks` then `parse_body_embeds`, both iterating `packet.body`. /simplify caught the double-pass and the duplicated 5-line loop body. The fix is `parse_body_links` over a combined `(!?)\[\[…\]\]` regex, branching on `group(1)` inside one loop; the two original parsers stay as one-line delegations to `_collect_links(regex, body)` so their public API is intact. Halves load-time regex iterations without complicating the per-parser surface. Pinned by the existing fixture-driven tests (which still call the original parsers and exercise the combined path indirectly via Workspace load).

- **No `WikilinkDiagnostic` discriminator.** /simplify flagged the formatter's `d.field == EMBEDS_FIELD` check as a leaky abstraction and proposed adding an `is_embed` field. Rejected: the task spec explicitly says "reuse the type"; the formatter and dataclass live in the same module (no cross-module leak); and the corner case (frontmatter `embeds: ["[[X]]"]` rendering as `embed ![[X]]` despite the source syntax being `[[X]]`) is acknowledged in ADR 0013 as acceptable v1 behavior. Adding the discriminator would carry the same disambiguation twice — once via field, once via flag.

- **`MENTIONS_FIELD` / `EMBEDS_FIELD` if-elif duplication NOT collapsed via mapping dict.** /simplify also flagged the parallel `if field == MENTIONS_FIELD … elif field == EMBEDS_FIELD …` blocks in three files (workspace, edges, diagnostics). A `_BODY_TARGETS = {MENTIONS_FIELD: …, EMBEDS_FIELD: …}` dict would consolidate them but only saves ~2 lines net (dict declaration eats the gain) and adds registry indirection. Per CLAUDE.md ("three similar lines is better than a premature abstraction") this is below threshold; when task 0032 lands a third edge source the right shape will become visible. Pinned-by-omission.

- **Existing `obsidian_vault_ws` extended in place, not split.** `Embedder.md` and `MixedRef.md` were added to the existing fixture rather than created as a parallel `obsidian_embeds_ws`. Keeps fixture maintenance concentrated; the trade-off is that test failures in mentions tests could now in theory be caused by embed-fixture changes, but the field-based separation in the engine means this hasn't bitten so far (and `test_diagnose_mentions_unaffected_by_embeds` pins the no-leak claim directly).

- **Out of scope per task and ADR 0013:** recursive embed expansion (transcluded body content is not indexed); attachment loading (`workspace.packets` stays markdown-only); frontmatter `![[X]]` parsing (Obsidian doesn't render frontmatter, so the prefix is meaningless there); configurable `body_embed_edge_type` (default `embeds`, future config swap is one-line per ADR 0012); sub-file block/heading reference targeting (resolution stays at the file level for both wikilinks and embeds).
