---
$schema: wanda-ide/spec/1
id: '0008'
title: 'Fix the fmql README where it disagrees with the code'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The README''s setup commands for working from source work at the repository root, such as `uv sync --group dev`.'
    state: done
  - id: ac-2
    text: 'The README no longer gives `pip install -e ''.[dev]''` or `uv sync --extra dev`.'
    state: done
  - id: ac-3
    text: 'The README says that a relative path read on stdin, as by `fmql query -`, is taken from the workspace root.'
    state: done
  - id: ac-4
    text: 'The README says that a relative path given to `fmql serialize -w` is taken from the current folder.'
    state: done
  - id: ac-5
    text: 'The editing example uses `today+0d`, not `today()`.'
    state: done
  - id: ac-6
    text: 'Every Cypher query in the README''s code blocks parses.'
    state: done
  - id: ac-7
    text: 'The README says that `+` with a missing or null value on either side gives null.'
    state: done
  - id: ac-8
    text: 'The README''s example says that `SET t.tags = t.tags + "x"` on a document with no tags writes an empty `tags`.'
    state: done
  - id: ac-9
    text: 'The README says that only two values of mismatched types are an error for that document.'
    state: done
  - id: ac-10
    text: 'The README''s section on folder links says that a link to a folder with no index file gives the `directory_no_index` warning.'
    state: done
  - id: ac-11
    text: 'The README says that fmql writes YAML with a mapping indent of 2, a sequence indent of 4 and a dash offset of 2.'
    state: done
  - id: ac-12
    text: 'The README''s CLI table lists every command that `fmql --help` shows, `fmql version` included.'
    state: done
  - id: ac-13
    text: 'The hero image''s alt text describes what it shows: a task file opened with `bat`, a semantic `fmql search` picked from with `fzf`, an `fmql update` that adds a tag, with its diff and prompt, and then `git diff`.'
    state: done
  - id: ac-14
    text: 'Only the README changes.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Fix the fmql README where it disagrees with the code

## Goal

The fmql README, which is also the root README and the PyPI page, is wrong in eight places that the code settles. Fix them.

## Notes

The root README is a link to `packages/fmql/README.md`, which is also the PyPI page.

## Report

- ac-1: Both setup blocks (From source and Development) now give `uv sync --group dev`, the root pyproject.toml's dev dependency group; run at the repository root it exited 0, installed fmql and fmql-semantic plus the dev tools, left uv.lock unchanged, and `pytest`, `ruff`, `black` and `fmql version` (0.3.0) then ran.
- ac-2: Removed `pip install -e '.[dev]'` and `uv sync --extra dev`; `grep` finds neither in the README, and `uv sync --extra dev --dry-run` fails with "Extra `dev` is not defined".
- ac-3: The Workspace-relative paths paragraph now says a relative path read on stdin (`fmql query -`, `fmql update '…' -`) is taken from the workspace root, as `read_packet_ids_from_stdin` in cli/_paths.py does (ADR 0019); piping `tasks/a.md` into `fmql query - -w <tmp>/ws` from another folder printed `tasks/a.md`.
- ac-4: The same paragraph says a relative path given to `fmql serialize -w` is taken from the current folder (cmd_serialize.py normalizes it against the cwd); `fmql serialize tasks/a.md -w <tmp>/ws` from outside failed with "path outside workspace" and a path relative to the current folder worked.
- ac-5: The editing example now reads `... AND t.due_date < today+0d SET t.status = "escalated"`; a dry run on a temp workspace escalated the overdue task.
- ac-6: A throwaway script pulled every query given to `fmql query|update|subgraph` from the README's code blocks and ran it through `fmql.cypher.parse_cypher`: before the fix 43 of 44 parsed (the `today()` one failed), after it 44 of 44 parse.
- ac-7: The binary `+` row of the SET table now says a missing or null value on either side gives null, as `_eval_add` in cypher/expr.py does; `SET t.q = 1 + t.missing` on a temp workspace wrote `q:` (null).
- ac-8: The `+` row and the Portability tip say `SET t.tags = t.tags + "x"` on a document with no tags writes an empty `tags:` (null); on a temp workspace it wrote `tags:` with no error, and a document with `[one]` got `[one, x]`.
- ac-9: The `+` row says only two values of mismatched types (such as `string + number`) are an error, and only for that document, which is skipped while the others are written; `SET t.p = t.priority + 1` with one string priority reported `!! tasks/b.md: cannot add str and int` and `2 changed, 1 skipped (error)`.
- ac-10: The Directory links section now says a link to a folder with no index file gives the `directory_no_index` warning, naming the folder and the index filenames tried (`tried_indexes` in diagnostics.py), and links to Diagnostic kinds; a temp `[gtm](../gtm/)` link gave that warning under `fmql query --diagnose` and from `fmql subgraph`.
- ac-11: The Formatting paragraph now says fmql writes YAML with a mapping indent of 2, a sequence indent of 4 and a dash offset of 2, matching `rt.indent(mapping=2, sequence=4, offset=2)` in yaml_io.py; an edit on a temp workspace wrote `tags:` with `  - one` under it.
- ac-12: Added a `version` row to the CLI table, which now lists all 10 commands `fmql --help` shows (query, describe, update, subgraph, search, index, list-backends, serialize, deserialize, version).
- ac-13: The hero image's alt text now describes, checked against frames pulled from packages/fmql/docs/hero.gif: a task file opened with `bat`, a semantic `fmql search` picked from with `fzf`, an `fmql update` that adds a `tech-debt` tag with its diff and confirm prompt, then `git diff`.
- ac-14: This task's edit touches packages/fmql/README.md alone (11 insertions, 9 deletions); checked with `git status --short` that every other changed file belongs to another task of the batch or is a task file.
