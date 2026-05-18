---
id: 0019
title: "`-` as a CLI positional reads packet ids from stdin, not Cypher text"
status: accepted
date: 2026-05-18
context_task: 0008
---

## Context

Task 0008 makes CLI paths workspace-relative everywhere — including paths
read from stdin. The acceptance criteria call out the pipeline

```bash
fmql query <ws> 'MATCH (t) RETURN t' --format paths | fmql query <ws> -
```

as the canonical round-trip test: piping the path output of one `fmql query`
into another should reproduce the same packet set regardless of the cwd at
each step. That only works if `fmql query <ws> -` interprets stdin as a list
of packet ids — but Unix convention is for a leading `-` positional to mean
"read this argument from stdin" (whichever argument the positional happens to
fill). For `fmql query`, the only positional is the Cypher query text, so
the conventional reading would be "read Cypher from stdin" — and the
round-trip example would break because the piped output is a path list, not
Cypher.

`fmql update` is more pointed still: its positional is also a Cypher query
(with required `SET`/`REMOVE`), and the natural piped use is

```bash
fmql query … --format paths | fmql update '<SET clause>' -
```

where `-` constrains the MATCH set to the piped ids while the SET stays
explicit. The Unix-convention reading ("Cypher from stdin") would mean the
SET text comes from stdin too, which contradicts the explicit SET in the
example.

## Decision

1. **`fmql query <ws> -` reads packet ids from stdin.** Each non-blank,
   non-`#` line is normalized through `cli/_paths.normalize_to_workspace`
   and used as the seed set for the query. The result is identical to what
   `fmql query <ws> 'MATCH (t) WHERE t._id IN [...] RETURN t'` would have
   produced. `--follow`, `--search`, `--limit`, `--format` all chain after
   the seed set exactly as they would on a regular Cypher result.

2. **`fmql update '<CYPHER>' -` adds a second optional positional `-`.**
   The Cypher query stays in the first positional and must still contain a
   `SET` or `REMOVE`. The stdin ids are passed to
   `cypher.executor.compile_cypher_ast` as `pre_filter_ids`, where they
   intersect with the candidate set for the *first* (anchor) pattern
   variable. This means the update only writes to packets that are both in
   the stdin set *and* match the MATCH/WHERE constraints. Multi-variable
   patterns enumerate edge targets normally from the filtered anchors.

3. **Stdin reading is lenient on blanks and `#` comments.** Both are
   skipped silently so users can pipe annotated path lists from tools that
   emit them (e.g. `grep -l '^status: todo' tasks/*.md | fmql query -`).

4. **Relative paths on stdin default to workspace-root, not cwd.** The
   round-trip test `fmql query … --format paths | fmql query -` must
   succeed regardless of the cwd at each step. Since the source command
   emits workspace-relative paths, the consumer interprets relative paths
   against the same frame — `tasks/a.md` on stdin always means
   `<workspace>/tasks/a.md`, never `<cwd>/tasks/a.md`. Absolute paths
   continue to follow the inside/outside-workspace rules from
   `normalize_to_workspace`. Positional path args on the *command line*
   keep the cwd-rooted interpretation (shell convention).

5. **Out-of-workspace paths on stdin fail loudly.** Each line goes through
   `normalize_to_workspace`, which raises `FmqlError` (CLI exit code 2)
   when the path resolves outside the workspace root. Paths that are
   workspace-relative but reference no packet are silently dropped by the
   existing `IdSetStage` intersection — consistent with how `Query.where`
   handles non-matching ids today.

## Consequences

- **Round-trip example works literally.** Both commands in the pipeline
  refer to a real CLI shape; no documentation gloss is needed.
- **`fmql query <ws> -` cannot read Cypher from stdin.** Users who want
  that need a shell construct (`fmql query <ws> "$(cat query.cypher)"`).
  We don't see a real workflow that would prefer Cypher-from-stdin over
  packet-ids-from-stdin: the latter is the natural shape for shell
  pipelines, the former is solved by command substitution.
- **`fmql update` grows a second positional.** Typer accepts trailing
  optional positionals; existing invocations without `-` are unaffected.
  Anything other than `-` in that slot errors clearly with the supported
  shape, so accidental typos surface immediately rather than silently
  changing semantics.
- **`compile_cypher_ast` gains an optional keyword arg.** Additive change;
  the parameter defaults to `None` (no filtering) and only `cmd_update`
  currently passes it. `fmql-semantic` does not call this function, so the
  change is internally scoped.
- **The first-anchor-only pre-filter is a documented choice.** Filtering
  every bound variable's pid would refuse otherwise-legitimate edge
  traversals (`MATCH (a)-[:f]->(b)` with stdin = `[a.md]` would drop `b`
  candidates that aren't in stdin). Filtering only the anchor matches the
  shell intuition: stdin is the *seed set*; edges fan out from there.

## Alternatives considered

- **Read Cypher text from stdin (Unix convention).** Rejected: breaks the
  task's canonical round-trip example and offers no workflow advantage
  over `$(cat …)` shell substitution.
- **Separate `--from-stdin` flag, keep positional as Cypher.** Rejected:
  three extra characters per invocation, no parsing benefit. Typer cleanly
  distinguishes the positional `-` shape, and `-` for stdin reads is the
  cross-tool convention (`git apply -`, `tar -`, `kubectl apply -f -`).
- **Drop MATCH from `update` when `-` is present.** Rejected: bigger
  grammar carve-out (`fmql update '-' SET ...` vs `fmql update '<CYPHER>' -`
  with valid Cypher in slot 1). Keeping the Cypher slot well-formed means
  the parser, validator, and error messages stay unchanged whether stdin
  is in use or not.
- **Pre-filter every node variable's pid, not just the anchor.**
  Rejected: would silently drop legitimate edge targets that didn't appear
  on stdin, which a `MATCH (a)-[:f]->(b)` pattern explicitly invites
  through the edge.
- **Error on unknown ids in stdin (no silent drop).** Deferred: the
  current `IdSetStage` behavior is intersect-with-workspace, which is what
  shell pipelines want. A future `--strict-stdin` flag could opt into
  hard-fail semantics if a real workflow needs it.

## Composition notes

- Composes with task 0004's unified `--workspace/-w`: the workspace is
  resolved exactly once at the top of each command and passed to
  `normalize_to_workspace` for every stdin line.
- Composes with the existing `IdSetStage` (`packages/fmql/src/fmql/query.py`):
  `cmd_query`'s stdin path constructs the stage directly; `cmd_update`
  goes through the executor's new `pre_filter_ids` keyword.
- Leaves `fmql serialize` outside the stdin shape — it operates on a
  single document, and the natural CLI is to pipe markdown text (already
  handled by `fmql deserialize`).
