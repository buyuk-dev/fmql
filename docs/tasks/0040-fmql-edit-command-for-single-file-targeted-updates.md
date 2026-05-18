---
id: 0040
title: "`fmql edit FILE '<Cypher SET/REMOVE>'` — single-file targeted edits"
status: open
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [cli, cypher, ergonomics]
depends_on: []
phase: cli
---

## Goal

The 0.3.0 consolidation removed `fmql set` / `fmql append` / `fmql remove` / `fmql rename` / `fmql toggle` in favor of `fmql update '<Cypher>'` with a MATCH+WHERE clause. That worked for the bulk case but left a gap for the single-file case: an agent or script that already knows the exact file path shouldn't have to write a full MATCH+WHERE for it.

Current workaround: `fmql query 'MATCH (t) WHERE t.path = "backlog/0042-foo.md" SET t.refine = false'`. Workable but ceremony-heavy for one file.

Proposed shape: `fmql edit FILE '<Cypher SET/REMOVE clause>'` — composes `MATCH (t) WHERE t.path = "FILE"` and prepends it to the user's clause. No new value parsing, no new flags, no new quoting story. Cypher SET handles typed values cleanly.

```bash
fmql edit backlog/0042-foo.md 'SET t.refine = false, t.updated = "2026-05-17"'
fmql edit backlog/0042-foo.md 'REMOVE t.blocked_reason'
fmql edit backlog/0042-foo.md 'SET t.status = "done" REMOVE t.blocked_reason'
```

## Acceptance criteria

- [ ] `fmql edit FILE '<clause>'` accepts a workspace-relative path and a Cypher SET/REMOVE clause.
- [ ] Internally rewrites to `MATCH (t) WHERE t.path = "FILE" <clause>` and reuses the existing update execution path (diff preview, --dry-run, --yes).
- [ ] Multiple SET assignments supported via Cypher comma syntax (already in the parser).
- [ ] Combined SET and REMOVE in one clause supported (already in the parser).
- [ ] Clear error when FILE doesn't exist in the workspace, or path is outside the workspace.
- [ ] Clear error when the user clause is not a valid SET/REMOVE clause (no bare MATCH, no full query).
- [ ] Allows `RETURN` in the user clause for post-edit feedback (uses existing execution path semantics).
- [ ] Documentation: README section, examples for common single-field-flip and multi-field-update cases.
- [ ] Tests covering: single SET, multiple SETs, REMOVE, SET+REMOVE combined, RETURN after SET, error on missing file, error on path outside workspace, error on malformed clause.

## Notes

The composition argument is the key win: no parser changes for value handling (Cypher SET already handles list/dict/string/number values cleanly), no `--set key=value` flag proliferation, same dry-run/confirm machinery as `update`.

Out of scope for v1:
- Stdin path input (`fmql edit - '<clause>'`). Stylistic shorthand, can be added later if useful.
- Multi-file (`fmql edit FILE1 FILE2 '<clause>'`). If you have multiple files, use `fmql update` with `MATCH (t) WHERE t.path IN [...]` — the bulk case is already covered.
- Filter-style content transformation (read content from stdin, edit, write to stdout). Different operation; doesn't fit the workspace-file contract.

Surfaced by task 0005 in `wandaos/templates` (scrum workspace template) — refinement-agent needs to flip `refine: false` on a single backlog item after processing, ingestion-agent might want similar targeted updates, daily-standup-agent harvesting responses into specific tickets, etc.
