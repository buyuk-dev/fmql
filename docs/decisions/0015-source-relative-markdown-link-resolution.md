---
id: 0015
title: Markdown-link resolution is source-relative with leading-slash workspace-root
status: accepted
date: 2026-05-17
context_task: 0032
supersedes: 0014 (section "Path-form resolution only — no basename fallback")
---

## Context

ADR [0014](0014-markdown-inline-links-fuse-with-wikilinks-under-mentions.md) section 2 specified that `[label](path.md)` targets resolve via a direct workspace-root membership check: `link.target in workspace.packets`. The rationale was that markdown links are *unambiguously* path-form (unlike wikilinks where `[[Strategy]]` could mean basename-or-path), so a single direct lookup is enough.

That decision was wrong about which root the path is relative to. **Every upstream tool that renders markdown — CommonMark, GitHub web, mkdocs, Hugo, Jekyll, Obsidian — resolves `[x](path.md)` relative to the source file's directory, not the workspace root.** Users coming from any of those tools (which is to say, every user) write inline links assuming source-relative semantics. Fmql's workspace-rooted-only interpretation:

- Marked `[Researcher](agents/researcher.md)` in `business/competition/WORKSPACE.md` as dangling, even though the file at `business/competition/agents/researcher.md` exists and the link renders correctly in every other tool.
- Could not resolve `..`-prefixed targets like `[strategy](../../notes/refined-strategy-april-2026.md)` at all (they aren't workspace-rooted from any directory).
- Caused real vaults to show as orphan-heavy in graph output (subgraph + viewer) when they aren't actually orphans in the source.

The decision needs to be corrected before the strategy abstraction (task [0033](../tasks/0033-pluggable-link-resolution-strategies.md)) is built — otherwise the strategy abstraction would lock in a broken default.

## Decision

### 1. Source-relative resolution by default

`resolve_markdown_link(link, workspace, source_pid)` resolves the target as follows:

- **Leading `/`**: strip the slash, look up the remainder workspace-rooted. `[x](/foo/bar.md)` → `foo/bar.md`. Matches the convention used by GitHub, mkdocs, and Hugo for root-relative content paths.
- **Otherwise**: source-relative. Join the target with the source packet's parent directory (`PurePosixPath(source_pid).parent`), then normalize segment-by-segment — collapse `.` (drop), `..` (pop one segment), and empty parts. Look up the normalized path in `workspace.packets`.
- **Walks above workspace root**: any `..` that would pop past the empty segment stack returns no candidates (dangling, same diagnostic channel as any other miss).

The signature gains a `source_pid: PacketId` parameter. The two call sites in `edges.py` (`iter_body_markdown_link_targets`, `resolve_item`) and two in `diagnostics.py` already have the source packet id in scope.

### 2. No fallback heuristic

A "try source-relative, fall back to workspace-rooted" mode was considered and rejected. Reasons:

- The fallback would silently change link semantics depending on filesystem layout. Adding a file at workspace root would change which packet an unchanged link resolves to — exactly the kind of layout-dependence ADR 0014 already rejected for wikilinks ("try multiple things, hope one works").
- Workspace-rooted-only behavior is still needed for some users (mkdocs-imported corpora). That use case is served by the strategy pattern (task 0033) — a config switch, not a hidden fallback.
- The diagnostic message is informative either way ("matches no packet"). A user with a broken link gets the same signal under either resolution rule.

### 3. Resolution remains direct-lookup, single-candidate

The corrected rule is still "compute the workspace path, check membership." No basename fallback, no alphabetical tiebreak, no ambiguity diagnostic. `MarkdownLinkResolution.candidates` remains a tuple of zero or one packet ids. The contrast with wikilinks (which can have multiple candidates and emit ambiguity diagnostics) is preserved.

### 4. Trailing slash, directory links: unchanged

A target like `[gtm](../gtm/)` is still processed by the existing parse-time normalization. The last path segment is empty (no extension), so `.md` is appended → `../gtm/.md`. The source-relative join + normalize produces something like `business/gtm/.md`, which doesn't exist in `workspace.packets` and surfaces as dangling. Directory-as-index resolution (e.g., resolving to a `WORKSPACE.md` or `index.md` inside the directory) is out of scope here; it can be added later as an extension of the strategy.

### 5. `.md` is appended only when the target has no extension

The parse-time `.md` append (`_normalize_target` in `markdown_links.py`) previously fired whenever the target didn't end with `.md`, mangling `[…](photo.png)` into `photo.png.md` and producing nonsensical lookups. The corrected rule: append `.md` only when the last path segment contains no `.` at all. `[…](Note)` → `Note.md` (markdown shorthand), `[…](photo.png)` → `photo.png` (left alone, dangles because fmql indexes `.md` only — but the dangling diagnostic shows the path the user wrote, not the mangled form).

Trade-off: a user who writes `[…](My.Notes)` expecting the dotted-stem to be a markdown file no longer gets automatic `.md` append. The lenient mode was a fmql-specific quirk; every standard markdown renderer treats `My.Notes` as a literal path, no extension inference. Strict matches convention.

## Rationale

### Why source-relative is correct, not just popular

Every markdown renderer treats `[x](foo.md)` as a relative URL with the source file's containing directory as the base. This isn't just convention — it's how the underlying HTML resolution works (`<a href="foo.md">` rendered into a page at `…/business/competition/WORKSPACE.html` resolves to `…/business/competition/foo.md`). Fmql's workspace-rooted-only rule was a fmql-specific behavior that diverged from every tool that touches the same files. Diagnosis: a vault rendered correctly in every preview was reported as broken by fmql. Diagnosis-of-diagnosis: ADR 0014 conflated "the path syntax `[label](path)` *is* a path" (true) with "the path is anchored at the workspace root" (false — it's anchored at the source).

The leading-`/` rule is the other half of the CommonMark/web convention: an absolute URL in a content tree is rooted at the tree's top. This is how mkdocs resolves `[x](/index.md)` and how GitHub resolves a link to `/README.md` from a nested file.

### Why this supersedes ADR 0014 section 2, not all of it

ADR 0014's other decisions stand:

- Body inline links fuse with wikilinks under `mentions` (section 1) — unchanged.
- Separate `MarkdownLinkDiagnostic` type (section 3) — unchanged; only the resolution rule that produces "unresolved" diagnostics changes.
- Percent-decoding for markdown links only (section 4) — unchanged; orthogonal to the anchor question.

Only the resolution rule itself flips. The supersession is partial, captured in the frontmatter `supersedes:` field for traceability.

### Why fix now, not after the strategy pattern

The strategy pattern (task 0033) introduces a `MarkdownLinkResolver` protocol with two built-in strategies. The default has to be one of them. If `WorkspaceRootResolver` stayed the default, every user would hit the same dangling-link problem and have to learn about the config key just to get the conventional behavior. Fixing the default first means the strategy pattern ships with `SourceRelativeResolver` already correct; users who *want* the legacy behavior have to opt in, which is the right polarity.

### Why require `source_pid` rather than optional with workspace-root fallback

An optional `source_pid` parameter (with workspace-root behavior when omitted) would let old callers keep working. Rejected because:

- Every real call site has the source pid in scope (it's how you got to the link in the first place).
- An optional parameter that silently changes behavior is exactly the kind of footgun ADR 0014 rejected for wikilinks. Either you know which file the link is in and resolve correctly, or you don't and you can't resolve at all.
- The two-line signature change is far less complex than the migration of one ambiguous call site would be.

### Why segment normalization, not `os.path.normpath`

`os.path.normpath` on POSIX strips trailing slashes and collapses `..`, but on Windows it converts `/` to `\` and the result is platform-dependent. `PurePosixPath.parts` plus an explicit walk gives platform-stable behavior and makes the "above-root → dangling" branch explicit.

## Consequences

- **Real vaults stop showing false orphans.** The motivating case — `business/competition/WORKSPACE.md` and its descendants in a real workspace — now resolves correctly. Subgraph + viewer reflect the actual link structure.

- **Workspace-rooted-only vaults break.** Anyone whose vault was authored assuming the ADR 0014 rule sees their links go dangling. Diagnostics surface every one. The mitigation lands in task 0033: set `markdown_link_resolver: workspace-rooted` in WORKSPACE.md frontmatter. No automatic fallback — the failure is explicit, the fix is one line.

- **Signature change.** `resolve_markdown_link` gains a required `source_pid` positional argument. Internal callers (`edges.py`, `diagnostics.py`) are updated in the same change. External consumers using the public function need to pass the source pid; the change is mechanical.

- **Tests updated.** Existing tests at workspace root happen to produce the same results under either rule (source-relative from root *is* workspace-rooted). They're updated to pass the new argument. New tests cover the cases where the rules diverge (nested source, `..` paths, leading `/`, above-root walks).

- **Frontmatter whole-value markdown links get the same rule.** A property value like `canonical: "[strategy](Strategy.md)"` resolves source-relative to the file containing the frontmatter, same as a body link. This is the right symmetry — author intent doesn't change between frontmatter and body.

- **Diagnostic format unchanged.** The "matches no packet" warning still fires with the same `link [...](raw)` shape. Users grep their files using the raw URL string, which is identical to what they wrote.

- **No CLI surface change.** No new flags, no behavioral change visible at the query layer beyond which packets are reachable. The strategy abstraction (task 0033) adds a config key; this ADR only changes the default rule.

## Alternatives considered

- **Keep workspace-rooted as the default, add source-relative as an opt-in.** Rejected — would require every existing user to flip the config to get the conventional behavior. Default should match the universal convention.
- **Try source-relative first, fall back to workspace-rooted.** Rejected — layout-dependent behavior, same anti-pattern ADR 0014 rejected for wikilinks. See decision section 2.
- **Resolve relative to the workspace root if the target has no `/`, source-relative if it does.** Rejected — splits the CommonMark convention in a non-standard way. Confusing for users who learned markdown anywhere else.
- **Special-case `..` as workspace-rooted (since "above root" is meaningless).** Rejected — `..` from `business/competition/reports/foo.md` to `../../notes/x.md` is a perfectly valid source-relative expression resolving to `business/notes/x.md`. The "above-root" check fires only when the `..` count exceeds the depth.
- **Defer the fix and ship the strategy pattern with both rules selectable.** Rejected — the default has to be one rule, and the wrong default is worse than the temporary breakage of fixing it now. Plus, the strategy abstraction needs the source-relative implementation as the default anyway.
- **Resolve `[x](dir/)` as the index file inside `dir/`** (e.g., `dir/WORKSPACE.md` or `dir/index.md`). Rejected as out of scope here — a useful extension but orthogonal to the source-vs-workspace anchor question. Add later as a strategy capability.
