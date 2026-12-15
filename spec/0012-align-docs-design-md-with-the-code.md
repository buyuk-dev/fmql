---
id: '0012'
title: Align docs/design.md with the code
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The CLI examples (lines 64–66) use the commands as they are: a full Cypher query and `-w`, such as `fmql query ''MATCH (t) WHERE t.status = "active" AND t.priority > 2 RETURN t'' -w ./project`, the same with `--follow blocked_by --depth 3`, and `fmql describe -w ./project`.'
    state: open
  - id: ac-2
    text: 'No example uses a `File` class (lines 73–84), which `fmql` does not have; single-file edits are shown the way the code does them, with `fmql update` and `t.path = …`, or with `parse_file` and `serialize`.'
    state: open
  - id: ac-3
    text: 'The Python edit examples (lines 88–100 and 146–148) and the "Edit operations" principle (line 29) show that `.set()`, `.append()` and `.remove()` return an `EditPlan` that writes only on `.apply(...)`, and date comparisons call `today()` instead of passing the function.'
    state: open
  - id: ac-4
    text: 'The bulk `fmql update` example (line 111) uses `today+0d`, not `today()`.'
    state: open
  - id: ac-5
    text: 'The search principle (line 27) describes the plugin API as it is: the `ScanSearch` and `IndexedSearch` protocols in `fmql.search`, found through the `fmql.search_index` entry-point group, with the built-in `grep` backend; not a `search(query: str) -> Iterable[PacketId]` protocol.'
    state: open
  - id: ac-6
    text: '"Package shape" (line 156) names no `fmql[semantic]` or `fmql[sqlite]` extra; semantic search is the separate `fmql-semantic` package.'
    state: open
  - id: ac-7
    text: '"Status" (line 161) says the design is built and released, not "Design phase".'
    state: open
  - id: ac-8
    text: 'Only `docs/design.md` changes.'
    state: open
---

# Align docs/design.md with the code

## Goal

Make `docs/design.md`, the project's design overview, describe the library and CLI that exist, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`docs/design.md`"; `.wanda/architecture/architecture.md`, "Where the documents and the code differ", lists the same). The document was written before the code and has been updated in places (its `fmql update` examples at lines 104–113 and 145 are current), so it is a living document, not a decision record.

- **CLI (ac-1).** The bare-filter form (`'status = "active"'`) was qlang, deleted in 0.3.0 (`packages/fmql/CHANGELOG.md`, commit `93374e5`). Every workspace command takes `--workspace/-w`; none takes a positional workspace (`packages/fmql/src/fmql/cli/`).
- **`File` (ac-2).** `packages/fmql/src/fmql/__init__.py` exports no `File`; `packages/fmql/tests/test_public_api.py` pins the export list. Single-file Python edits are `parse_file` + `serialize` (README, "Use fmql as a frontmatter parser") or a `Query` narrowed to one packet.
- **Edit plans (ac-3).** `Query.set/append/remove/rename/toggle` in `packages/fmql/src/fmql/query.py` return an `EditPlan` (`edits.py`); nothing is written until `plan.apply(confirm=False)` or `plan.apply(confirm_fn=…)`. `apply(confirm=True)` with no `confirm_fn` reads `/dev/tty` through `fmql.cli._run.confirm_prompt`. `today` is a function (`fmql.today`, `dates.py`); `due_date__lt=today` compares against the function object and matches nothing.
- **`today()` (ac-4).** Not in the grammar (`packages/fmql/src/fmql/cypher/grammar.lark`, `DATE_OFFSET`); a parse error when run.
- **Search (ac-5).** `packages/fmql/src/fmql/search/protocol.py`, `registry.py`, `backends/grep.py`; `docs/plugins.md` describes it.
- **Extras (ac-6).** `packages/fmql/pyproject.toml` has no `[project.optional-dependencies]`; the 0.2.0 CHANGELOG entry removed the placeholder `fmql.contrib.semantic` and `fmql.contrib.sqlite` modules.
- **Status (ac-7).** `fmql` 0.3.0 is the last tag (`core-v0.3.0`); `fmql-semantic` is tagged up to `semantic-v0.1.2`.
- The comparison table and the "Concrete use case" queries were checked: `where`, `follow(depth="*", direction="reverse")`, `group_by(...).count()` and `.aggregate(count=Count(), points=Sum("points"))` exist as shown.
