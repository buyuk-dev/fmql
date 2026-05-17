---
id: 0033
title: Pluggable markdown-link resolution strategies
status: open
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [parser, edges, markdown, config, strategy]
depends_on: [0032]
phase: parser
---

## Goal

Make markdown-link resolution pluggable so workspaces can opt in to a non-default rule without forking the parser. Task [0032](0032-markdown-inline-links-support.md) shipped a fixed workspace-rooted lookup; that was corrected to source-relative + leading-`/` workspace-rooted (ADR [0015](../decisions/0015-source-relative-markdown-link-resolution.md)) because the workspace-rooted-only behavior contradicted every upstream tool (GitHub, mkdocs, Obsidian, CommonMark). Now lift the rule into a strategy abstraction so:

1. The default (`SourceRelativeResolver`) keeps the corrected behavior.
2. Workspaces importing content from tools that *do* emit workspace-rooted paths (mkdocs migrations, certain wiki exports) can switch to `WorkspaceRootResolver` instead of rewriting links.
3. Future strategies (custom basename heuristics, per-directory rules, plugin-defined resolvers) plug in without touching `markdown_links.py`'s core or every call site.

This is structurally parallel to the existing per-field `Resolver` protocol for frontmatter items — just scoped to markdown inline links rather than arbitrary frontmatter scalars.

## Acceptance criteria

### Strategy protocol

- [ ] New `MarkdownLinkResolver` protocol in `fmql/markdown_links.py`:
  ```python
  class MarkdownLinkResolver(Protocol):
      def resolve(
          self,
          link: MarkdownLinkTarget,
          workspace: Workspace,
          source_pid: PacketId,
      ) -> MarkdownLinkResolution: ...
  ```
- [ ] The module-level `resolve_markdown_link(link, workspace, source_pid)` function delegates to the workspace's configured strategy. Existing callers don't need to know which strategy is in use.

### Built-in strategies

- [ ] `SourceRelativeResolver` — current ADR 0015 behavior:
  - Leading `/` → strip, workspace-rooted lookup.
  - Otherwise → source-relative join, normalize `..`/`.`, look up.
  - Walks above workspace root return no candidates.
- [ ] `WorkspaceRootResolver` — pre-ADR-0015 behavior:
  - Always workspace-rooted, no source-relative interpretation.
  - Equivalent to current `resolve_markdown_link` if it ignored `source_pid` and looked up `link.target` directly.
  - Retained so legacy vaults / mkdocs-shaped corpora can keep working without a rewrite.
- [ ] Both strategies live in `fmql/markdown_links.py` (small, self-contained classes). No dynamic discovery, no plugin entry points — see "Out of scope."

### Config wiring

- [ ] WORKSPACE.md frontmatter accepts a new key under the existing `fmql:` block:
  ```yaml
  fmql:
    markdown_link_resolver: source-relative   # default; or "workspace-rooted"
  ```
- [ ] `fmql/config.py` gains `read_markdown_link_resolver(cfg)` returning a `MarkdownLinkResolver` instance. Unknown values raise a clear `ConfigError` listing valid options.
- [ ] `Workspace.__init__` stores the configured strategy on `self.markdown_link_resolver`. Programmatic override via constructor kwarg `markdown_link_resolver=…` mirrors the existing `resolvers=…` / `default_resolver=…` kwargs.
- [ ] `resolve_markdown_link` reads `workspace.markdown_link_resolver` (no separate parameter). Call sites in `edges.py` and `diagnostics.py` are unchanged after the refactor.

### Tests

- [ ] In `packages/fmql/tests/`:
  - `SourceRelativeResolver` round-trip: sibling, `..`, `./`, leading `/`, walks-above-root → None. (Most already exist after ADR 0015; reuse the existing fixtures, parameterize by strategy.)
  - `WorkspaceRootResolver` round-trip: same link strings resolve to workspace-rooted targets, even when source is in a subdirectory. Explicit pin that source-relative resolution is *not* attempted.
  - Config parsing: valid string → correct strategy; `markdown_link_resolver: unknown` → `ConfigError`; absent → default (`SourceRelativeResolver`).
  - `Workspace` construction with explicit `markdown_link_resolver=WorkspaceRootResolver()` overrides config.
  - End-to-end CLI test (`tests/cli/`): a workspace with `markdown_link_resolver: workspace-rooted` resolves `[x](agents/researcher.md)` from a nested source to the workspace-rooted target, where the same input under default config does not.

### Docs

- [ ] README: extend the "Markdown inline links" section with a "Resolution strategy" subsection showing both built-ins and the `WORKSPACE.md` config snippet. Cross-link ADR 0015 (the default rule) and the new ADR for the strategy pattern.
- [ ] New ADR (0016 or next available): "Markdown-link resolution is per-workspace strategy." Captures: why a protocol (parallel to `Resolver`), why only two built-ins (no plugin discovery yet), why config-only (no CLI flag).
- [ ] `make format && make lint && make test` clean.

## Notes

### Why not also extract wikilink resolution

Wikilink resolution is a different shape (basename-stem with alphabetical tiebreak vs. path-form direct lookup) and the current behavior already matches Obsidian's vault-rooted convention. Pluggable wikilink strategies would let users opt in to Logseq-style source-relative basename search, but that's a separate user request and a bigger surface (the basename index would need a per-strategy variant). Hold for a follow-up; revisit if a real workspace asks.

### Why config-only, no CLI flag

The resolution strategy is a property of the workspace (the corpus author picked it when writing the notes). Letting a CLI invocation override it would mean the same query against the same vault gives different graphs depending on flags — confusing and bug-bait. Anyone who needs a one-off override can pass `markdown_link_resolver=…` via the Python API; the CLI stays config-driven.

### Why two strategies, not three

A third "strict source-relative — leading `/` is also source-relative" mode was considered. Rejected: no upstream tool behaves that way (every markdown renderer treats `/foo` as root-relative), and offering it would invite users to write non-portable links. Two strategies cover every observed migration story.

### Why a separate strategy abstraction (vs reusing `Resolver`)

The existing `Resolver` protocol resolves bare strings in frontmatter to packet ids — it doesn't carry the `MarkdownLinkTarget` shape (raw vs. target, percent-decoded, fragment-stripped) and doesn't return a `MarkdownLinkResolution` (target + candidates tuple). Coercing markdown-link resolution into the `Resolver` shape would require wrapping/unwrapping at every call site. A dedicated protocol is cleaner and keeps the diagnostic surface (`MarkdownLinkDiagnostic` consumers) typed.

### Why no migration shim

ADR 0015 already changed default behavior. Anyone whose vault relied on the pre-ADR-0015 workspace-rooted behavior is broken *today* — this task gives them a config key to flip, not a silent fallback. The diagnostic warnings already point at the broken links. No automatic "try source-relative, fall back to workspace-rooted" mode; that gives unpredictable graphs and was rejected in ADR 0014's section 2 rationale (rejection #3, "try both forms").

## Out of scope

- Plugin entry points / dynamic strategy discovery (`importlib.metadata.entry_points`). Two built-ins cover every real migration; extension can come if someone actually needs it.
- Per-field markdown-link strategies (e.g., different resolver for `mentions` vs `canonical`). The workspace-wide setting is sufficient.
- Wikilink resolution strategies. See "Why not also extract wikilink resolution" above.
- CLI override flag. See "Why config-only" above.
- A strategy that emits diagnostics on `..`-walks-above-root (currently silent — the link just doesn't resolve, and a normal "matches no packet" diagnostic fires). If users find this confusing, a follow-up can add a dedicated diagnostic kind.
