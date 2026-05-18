---
id: 0018
title: "`fmql subgraph` emits resolver-mismatch warnings unconditionally"
status: accepted
date: 2026-05-18
context_task: 0007
---

## Context

`fmql subgraph` collects a reachability closure by walking declared edge
fields (`--follow blocked_by`, etc.). If the configured resolver doesn't
match the values stored in those fields — e.g. `--follow blocked_by` bound
to `uuid` against a field that holds integer ids — the traversal produces
empty edges silently. The diagnostic channel introduced in task 0001
(`emit_resolver_warnings`) can surface this, but until this ADR it was
gated behind a `--diagnose` flag on `subgraph` (default off).

That gating defeats the purpose of subgraph. Other commands (`query`,
`update`) take an edge field as input only when the user explicitly opts
in via `--follow` or via the Cypher pattern; for those, the
performance-cost-versus-debug-value tradeoff favors opt-in. For
`subgraph`, the entire command exists to traverse edges — the user
already accepted "scan the workspace's edges" the moment they typed
`subgraph`. A silent empty-edge result is the worst-case UX: the user
sees no warning, no edges, and no signal that the resolver binding is
wrong.

Task 0007 also wanted to enrich the warning with a one-line summary of
the field's observed value-types — `depends_on observed as list[int] in
17 packets` — so users see the diagnosis next to the symptom. With the
warning gated, users wouldn't see the summary either.

## Decision

1. **`subgraph` emits resolver-mismatch warnings unconditionally.** The
   `--diagnose` flag is removed from `cmd_subgraph.py`; the command
   calls `emit_resolver_warnings` directly instead of going through
   `maybe_emit_warnings`. Workspace-level `fmql.diagnose: true` becomes
   irrelevant for `subgraph` — it always emits.

2. **`query` and `update` keep the existing `--diagnose` opt-in.** They
   touch edges only when the user writes a relationship pattern or
   passes `--follow`; the performance cost of an extra workspace scan
   per relationship field stays opt-in. Workspace-level
   `fmql.diagnose: true` continues to govern those commands.

3. **The warning's new `observed as <type> in N packets` line is part of
   the existing warning shape** (added to `format_warning`), not a
   separate output channel. It rides on the same conditional structure
   as the rest of the warning. So:
   - On `subgraph`: always shown when there is a mismatch.
   - On `query` / `update`: shown when `--diagnose` or
     `fmql.diagnose: true`.

## Consequences

- **Minor CLI break for `subgraph`.** Scripts invoking
  `fmql subgraph ... --diagnose` will fail with "no such option". The
  behavior they were after (warnings emitted) is now the default.
- **No `--no-diagnose` escape hatch for `subgraph`.** If a future user
  reports the warning scan as a real performance problem on very large
  workspaces, the right fix is a per-field opt-out (`--skip-diagnose
  blocked_by`) rather than restoring the all-or-nothing flag — but the
  scan is cheap enough today that we don't pay the complexity cost
  upfront.
- **Wikilink and markdown-link diagnostics also become unconditional for
  `subgraph`.** `emit_resolver_warnings` bundles all three channels.
  Acceptable: `subgraph` traverses references, so unresolved wikilinks
  and markdown links in the seed set are squarely on-topic.

## Alternatives considered

- **Keep `--diagnose` as a no-op for back-compat.** Rejected: an option
  that does nothing is clutter in `--help` and confuses readers. The CLI
  break is small (one flag, one command) and the migration is trivial
  (drop the flag).
- **Hide `--diagnose` but accept it silently.** Rejected: same clutter
  in the code, half the discoverability win. Typer doesn't make this
  particularly clean either.
- **Split `emit_resolver_warnings` so subgraph emits only resolver
  warnings (not wikilink / markdown-link).** Rejected as
  over-engineering: subgraph traverses edges via all three channels.
  Suppressing two of them under the same diagnostic call would be
  surprising; users debugging "why no edges?" want every channel's
  signal at once.
- **Move the `--diagnose` default to `True` on `subgraph` while keeping
  the flag for explicit opt-out.** Rejected: introduces a Typer
  three-state (default-True boolean with negation), and the opt-out
  case isn't a real user need today.

## Composition notes

- Composes cleanly with task 0001's `emit_resolver_warnings` —
  `subgraph` just calls it directly. No new helper.
- Composes with the `observed_kind` / `observed_in_list` extension on
  `FieldMismatch` in the same task: the extra line rides on the same
  emission path, so subgraph users get it automatically.
- The default-True nature of `subgraph`'s emission deliberately mirrors
  `subgraph`'s already-default-True `--include-origin` — when the
  command's whole purpose centers on a thing, the default is to do that
  thing.
