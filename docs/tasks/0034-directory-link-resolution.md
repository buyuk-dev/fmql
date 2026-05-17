---
id: 0034
title: Directory link resolution — `[label](dir/)` resolves to a configured index file
status: done
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [parser, edges, markdown, links]
depends_on: [0032]
phase: parser
---

## Goal

Markdown inline links to directories — `[gtm](../gtm/)`, `[competition](competition/)`, `[mkdocs-style](docs/foo/)` — currently dangle. ADR [0015](../decisions/0015-source-relative-markdown-link-resolution.md) explicitly defers directory-as-index resolution; this task picks it up.

Real vaults use trailing-slash links to point at "the section about X" without choosing a specific note inside it. mkdocs treats `[x](foo/)` as `foo/index.md`; Hugo and Jekyll do similar. fmql's workspace convention has `WORKSPACE.md` as the canonical section root, so `[x](foo/)` should preferentially resolve to `foo/WORKSPACE.md`, falling back to `foo/index.md` / `foo/README.md` for non-fmql-native vaults.

Without this, every trailing-slash link in a real vault becomes a dangler — fixable only by rewriting the author's link to an explicit filename, which loses the "link to the section, not a specific page" intent.

## Acceptance criteria

### Resolution

- [ ] When the markdown-link target ends with `/` (post-fragment/query strip, pre-`.md`-append), it's treated as a directory reference. The `.md` auto-append step is skipped for directory targets.
- [ ] Directory resolution iterates over a workspace-configured ordered list of index filenames. For each candidate name, the resolver checks `<directory>/<index_name>` against `workspace.packets` and returns the first match.
- [ ] Composes with ADR 0015 source-relative resolution: source-relative join + `..` normalization first produces the absolute directory path, then index-file lookup runs on the result. Leading `/` and source-relative both feed the same final lookup stage.
- [ ] If no index file matches, the link dangles (same outcome as today, but with the kind-specific diagnostic from task 0035 when that lands).

### Config

- [ ] WORKSPACE.md frontmatter accepts:
  ```yaml
  fmql:
    directory_link_indexes: [WORKSPACE.md, index.md, README.md]
  ```
- [ ] Default order when the key is absent: `[WORKSPACE.md, index.md, README.md]`. WORKSPACE.md first because it's fmql's section convention; index.md and README.md cover non-fmql-native vaults imported from mkdocs / GitHub-rendered docs.
- [ ] `fmql/config.py` gains `read_directory_link_indexes(cfg)`. Invalid config (non-list, empty list, non-string items) raises `ConfigError`.
- [ ] `Workspace.__init__` stores the configured list on `self.directory_link_indexes`. Programmatic override via `directory_link_indexes=…` kwarg.

### Tests

- [ ] Trailing-slash target resolves to the first matching index file. Pin the default-order precedence: a directory containing both `WORKSPACE.md` and `index.md` resolves to `WORKSPACE.md`.
- [ ] `directory_link_indexes: [index.md]` config flips the precedence and ignores `WORKSPACE.md`.
- [ ] Directory exists in the filesystem but contains no configured index file → dangling, surfaces as unresolved diagnostic.
- [ ] Directory doesn't exist at all → dangling.
- [ ] Source-relative trailing-slash: `[gtm](../gtm/)` from `business/competition/reports/foo.md` resolves to `business/gtm/<index>`.
- [ ] Leading-slash trailing-slash: `[t](/docs/)` resolves to `docs/<index>` from the workspace root.
- [ ] Composition with `..` walks-above-root: trailing `/` past the workspace root still returns no candidates.
- [ ] Programmatic override via `Workspace(root, directory_link_indexes=[…])` is respected over the config file.

### Docs

- [ ] README: "Markdown inline links" section gains a "Directory links" subsection with examples and the config snippet.
- [ ] New ADR (next available): "Directory links resolve via a configured index-file list." Captures: why an ordered list (vault portability), why `WORKSPACE.md` is the default first entry (fmql convention), the trade-off vs. a more flexible "search the directory for any `.md`" rule (rejected — non-deterministic).
- [ ] `make format && make lint && make test` clean.

## Notes

### Composition with task 0033

If the pluggable resolver strategy from task [0033](0033-pluggable-link-resolution-strategies.md) lands first, directory-index resolution becomes a capability of the `SourceRelativeResolver` and `WorkspaceRootResolver` strategies — both consult the workspace's `directory_link_indexes` after computing the resolved path. If 0034 lands first, the index lookup is hard-coded into `resolve_markdown_link` and the strategy work pulls it out later. Either order works; the config key and behavior stay stable across the refactor.

### Why an ordered list, not a single name

Real vaults mix fmql-native (`WORKSPACE.md`) and imported (`index.md`, `README.md`) shapes. A single-name config would force authors to either rename their files or rewrite their links on import. An ordered list lets one config serve a mixed vault — fmql-native sections use `WORKSPACE.md`, imported mkdocs sections use `index.md`, both work without rewriting.

### Why `WORKSPACE.md` is the default first entry

It's fmql's documented convention for section roots (see `business/competition/WORKSPACE.md` in the motivating vault). Defaulting to it means fmql-native vaults get directory links for free without config. Putting `index.md` first would optimize for the imported case at the cost of the native case — wrong polarity for a tool whose convention is `WORKSPACE.md`.

### Diagnostic shape

Until task 0035 lands, a failed directory resolution still surfaces as the generic "unresolved" `MarkdownLinkDiagnostic`. When 0035 ships, the directory case gets its own kind ("no index file in directory X; tried: …") with the list of attempted filenames so the author can either rename a file or extend the config.

## Out of scope

- Walking into nested directories looking for `WORKSPACE.md` (e.g., `gtm/` → `gtm/sub/WORKSPACE.md` if `gtm/WORKSPACE.md` doesn't exist). Rejected — non-deterministic, surprising; users should write the explicit path.
- Treating `[label](dir)` (no trailing slash) as a directory reference. The trailing slash is the explicit signal; without it, `dir` is a regular file lookup.
- HTML-style directory autoindex (`<a href="dir/">` rendering a generated listing). Not a vault-shaped concept.
- Attachment directories (image folders). Out of scope here — fmql indexes `.md` only, and image links are filtered at parse time anyway.
- Configurable per-field directory index lists. The workspace-wide setting is sufficient; revisit if a real workspace needs per-field overrides.
