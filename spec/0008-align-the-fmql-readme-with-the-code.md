---
id: '0008'
title: Align the fmql README with the code
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The "From source" block (line 39) and the "Development" block (line 748) give setup commands that work at the repository root, such as `uv sync` or `uv sync --group dev`, and neither `pip install -e ''.[dev]''` nor `uv sync --extra dev`: the root `pyproject.toml` has no `[project]` table and `dev` is a dependency group, so `uv sync --extra dev` fails with "Extra `dev` is not defined in any project''s `optional-dependencies` table".'
    state: open
  - id: ac-2
    text: '"Workspace-relative paths everywhere" (line 121) says that a relative path read on stdin (`fmql query -`, `fmql update ''…'' -`) is taken from the workspace root, while a relative positional path given to `fmql serialize -w` is taken from the current directory, as `packages/fmql/src/fmql/cli/_paths.py` does.'
    state: open
  - id: ac-3
    text: 'The `WHERE` value list (line 194) names ISO dates (`2026-05-01`) as a value only as the ISO-date decision below settles it; every other value form it names parses and compares as the README says.'
    state: open
  - id: ac-4
    text: 'The "Editing & safety" example (line 609) uses `today+0d`, not `today()`, and every Cypher query in the README''s code blocks parses with `fmql.cypher.parse_cypher` (checked with a throwaway script that is not committed).'
    state: open
  - id: ac-5
    text: 'The binary `+` row (line 294) and "Portability tips" (line 329) say that a missing or null value on either side gives null, so `SET t.tags = t.tags + "x"` on a packet with no `tags` writes an empty `tags:`; only two non-null values of mismatched types are a per-packet error.'
    state: open
  - id: ac-6
    text: 'The `SET`/`REMOVE` paragraph (line 286) says what `RETURN` shows after a write as the SET-with-RETURN decision below settles it.'
    state: open
  - id: ac-7
    text: 'The precedence line (line 417) and the `--resolver` entries (lines 139 and 388) give the resolver order as the resolver-precedence decision below settles it, for both a `--follow` walk and a Cypher MATCH relation.'
    state: open
  - id: ac-8
    text: '"Directory links" (lines 522–523) says that a directory link with none of the index files gives the `directory_no_index` warning (`… resolves to directory ''<dir>'' but no index file found (tried: …)`), as "Diagnostic kinds" already shows, and not a generic "matches no packet" warning.'
    state: open
  - id: ac-9
    text: '"Formatting" (line 631) names the layout the round-trip writer sets in `packages/fmql/src/fmql/yaml_io.py` (`rt.indent(mapping=2, sequence=4, offset=2)`): mapping indent 2, sequence indent 4, dash offset 2.'
    state: open
  - id: ac-10
    text: 'The "CLI reference" table (lines 105–115) lists every command `fmql --help` shows, `version` included.'
    state: open
  - id: ac-11
    text: 'The hero image''s alt text (line 12) describes what `packages/fmql/docs/hero.gif` shows: `bat` on a task file, a semantic `fmql search` piped into `fzf -m`, an `fmql update` adding a `tech-debt` tag with its diff and confirm prompt, then `git diff`.'
    state: open
  - id: ac-12
    text: 'Only `packages/fmql/README.md` changes (the root `README.md` is a symlink to it, so it follows), and `make lint` and `make test` pass.'
    state: open
---

# Align the fmql README with the code

## Goal

Make `packages/fmql/README.md`, which is also the root `README.md` and the PyPI page of `fmql`, say what the code does, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`packages/fmql/README.md`"). Each difference was checked by reading the code and, where marked "run", by running `.venv/bin/fmql` against a throwaway workspace under `/tmp`.

- **Setup commands (ac-1).** `pyproject.toml` at the root has `[tool.uv.workspace]` and `[dependency-groups] dev = [...]`, and no `[project]`. Run: `uv sync --extra dev --dry-run` at the root fails with "error: Extra `dev` is not defined in any project's `optional-dependencies` table". `pip install -e '.[dev]'` at the root builds a nameless `UNKNOWN` package (the leftover `UNKNOWN.egg-info/` comes from that) with no dev tools. CI runs `uv sync --group dev` (`.github/workflows/ci.yml`); `stack.md` gives the commands.
- **Relative paths (ac-2).** `read_packet_ids_from_stdin` in `packages/fmql/src/fmql/cli/_paths.py` sets `effective_cwd = workspace_root` (its docstring says why: so `fmql query … -f paths | fmql query -` round-trips from any directory). `serialize -w` calls `normalize_to_workspace` with the default `cwd`, the current directory. Run: from `/tmp/x`, `printf 'tasks/t1.md\n' | fmql query - -w ws` printed `tasks/t1.md`, while `printf 'ws/tasks/t1.md\n'` printed nothing (dropped as a path that names no packet).
- **ISO dates (ac-3).** `packages/fmql/src/fmql/cypher/grammar.lark` has no date literal: `value` is `ESCAPED_STRING | SIGNED_NUMBER | BOOL_KW | NULL_KW | DATE_OFFSET`, and `v_string` in `cypher/compile.py` only unquotes. Run: `WHERE t.due = 2026-05-01` is a parse error; `WHERE t.due = "2026-05-01"` returns nothing against `due: 2026-05-01`, because comparisons are type-strict (`filters._comparable`). The deleted qlang grammar (before commit `93374e5`) had no date literal either. So no Cypher query can compare a field to a fixed date; only the sentinels (`today+0d`, `now-1h`, …) work. The code may be the one at fault here: see the decision.
- **`today()` (ac-4).** Run: `WHERE t.due < today()` is a parse error. `.wanda/architecture/design.md` ("Words that are out of date") lists the same lines.
- **Binary `+` (ac-5).** `packages/fmql/src/fmql/cypher/expr.py`, around line 234: `if left is None or right is None: return None`. Run: `fmql update 'MATCH (t) WHERE t.title = "T1" SET t.tags = t.tags + "x"' --dry-run` showed `+tags:` and `1 changed`, no error. The README's own sentence on the same row ("`None` on either side yields `None`") and the 0.3.0 CHANGELOG ("`null` propagates") already agree with the code; only the "per-packet error" sentences are wrong. Neo4j also gives null for `null + x`.
- **SET with RETURN (ac-6).** `compile_cypher_ast` in `packages/fmql/src/fmql/cypher/executor.py` projects `RETURN` from the bindings before any write; `cmd_query.py` then runs the plan and prints `execution.result`. For `RETURN t --format json` it reads `ws.packets` after the write, so the frontmatter is the new one. Run with `--yes`: `MATCH (t) WHERE t.title = "T1" SET t.status = "archived" RETURN t.status, t.title` wrote `archived` and printed `active	T1`; `… SET t.status = "z" RETURN t --format json` printed `"status": "z"`. `packages/fmql/tests/test_cypher_set.py::test_set_with_return_runs_both` says "Pre-apply: result reflects pre-apply binding". The README promises Neo4j order (writes first, then RETURN); the code is inconsistent between the two RETURN shapes, so it may be the one at fault: see the decision.
- **Resolver precedence (ac-7).** Contract in `.wanda/architecture/architecture.md` ("`workspace` → resolvers"): an explicit `resolver=` wins, then the field's binding (`Workspace(resolvers=)`, then `WORKSPACE.md` `resolvers`), then the workspace default (`--resolver` on `query`/`update` sets it, then `Workspace(default_resolver=)`, then `WORKSPACE.md` `default_resolver`), then `path`. `--resolver` is an explicit resolver only on `--follow` (`cmd_query.py`) and on `subgraph` (`cmd_subgraph.py`). Run: with `WORKSPACE.md` binding `dep: id`, `fmql query 'MATCH (a)-[:dep]->(b) RETURN a, b' --resolver path` still followed the `id` binding. The README says `--resolver` beats `WORKSPACE.md`; the `--resolver` help says "Default resolver applied to every relationship". Spec `0002-regression-tests-for-workspace` (ac-3, ac-4) pins the current behaviour: if the decision goes to the README, those criteria change together with the code fix.
- **Directory links (ac-8).** `packages/fmql/src/fmql/diagnostics.py`, around line 393, builds the `directory_no_index` message (ADR 0017). Run with `--diagnose`: `warning: link [...](../gtm/) in tasks/t2.md (field 'mentions') resolves to directory 'gtm' but no index file found (tried: WORKSPACE.md, index.md, README.md)`.
- **Formatting (ac-9).** `packages/fmql/src/fmql/yaml_io.py` line 111. In ruamel's terms `sequence=4` is the sequence indent and `offset=2` the dash offset; the README calls 4 the "sequence offset".
- **CLI table (ac-10).** `packages/fmql/src/fmql/cli/main.py` registers ten commands; the table has nine (no `version`).
- **Hero alt text (ac-11).** What the GIF shows is in `.wanda/architecture/design.md` ("README visuals"); the alt text describes only `cat` and an `fmql update`. Frames can be pulled from the GIF to check (for example with Pillow, in a scratch folder outside the repository).
- Everything else in the README that was checked holds: the kwargs operator table (`filters._OPS`), null semantics, `LIMIT` rules, pseudo-fields, wikilink and markdown-link rules, the five diagnostic messages, `--fast`/`--strict` lists, the invalid-scalar warning text, `{header, body}` rules, and the "Writing a search backend" example.

## Decisions

- [ ] ISO date literals in `WHERE`: is the README right that `2026-05-01` is a value (then a separate spec adds a date literal to `packages/fmql/src/fmql/cypher/grammar.lark`, and this spec keeps the claim and waits for it), or is the code right (this spec drops ISO dates from the value list and says how to compare dates: sentinels only)?
- [ ] SET with RETURN: is the README right that `RETURN` shows the state after the write (then a separate spec makes `RETURN t.field` read after the write, and this spec keeps the sentence), or is the code right (this spec says that `RETURN` columns show the values from before the write, and `RETURN t --format json` the frontmatter after it)?
- [ ] Resolver precedence: is the README right that `--resolver` beats a `WORKSPACE.md` binding everywhere (then a separate spec changes `query`/`update` and spec 0002's ac-3 and ac-4), or is the code right (this spec gives the order in the Notes: explicit resolver, field binding, default resolver, `path`)?
