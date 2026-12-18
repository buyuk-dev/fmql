---
$schema: wanda-ide/spec/1
id: '0009'
title: 'Make one fmql agent skill, with semantic search in a reference file, and test its commands'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The fmql skill holds what the fmql-semantic skill taught, in `references/semantic.md`, linked from SKILL.md.'
    state: done
  - id: ac-2
    text: 'The fmql-semantic package no longer has a skill of its own, and WORKSPACE.md no longer lists one.'
    state: done
  - id: ac-3
    text: 'The skill tells the agent to read the semantic reference when semantic search is wanted, and to check with `fmql list-backends` that the semantic backend is installed.'
    state: done
  - id: ac-4
    text: 'The skill''s description says it also covers semantic search, and stays under 1024 characters.'
    state: done
  - id: ac-5
    text: 'The skill keeps a `name` that matches its folder.'
    state: done
  - id: ac-6
    text: 'The skill leaves flag lists and output shapes to `fmql <command> --help`, and tells the agent to read it.'
    state: done
  - id: ac-7
    text: 'A test finds that fmql accepts the arguments of every `fmql` command in the skill and its reference, and that every Cypher query in them parses.'
    state: done
  - id: ac-8
    text: 'That test runs in `make test` and needs no network.'
    state: done
  - id: ac-9
    text: 'The skill says when to use fmql rather than grep or a script.'
    state: done
  - id: ac-10
    text: 'The skill says to run `fmql describe` first on a workspace it does not know.'
    state: done
  - id: ac-11
    text: 'The skill says that comparisons never convert types, so a value of another type is left out of the result without an error.'
    state: done
  - id: ac-12
    text: 'The skill says to preview every edit with `--dry-run` before applying it with `--yes`.'
    state: done
  - id: ac-13
    text: 'The skill says that without `--yes` and without a terminal, an edit stops with an error and writes nothing.'
    state: done
  - id: ac-14
    text: 'The skill explains following references with `--follow` and with MATCH patterns, and names the resolvers `path`, `uuid`, `slug` and `id`.'
    state: done
  - id: ac-15
    text: 'The skill says that `IS NULL` matches a field that is missing or null, and `IS EMPTY` one that is missing, null or empty.'
    state: done
  - id: ac-16
    text: 'The skill compares dates only with relative dates such as `today+0d`.'
    state: done
  - id: ac-17
    text: 'The skill says that a file whose frontmatter does not parse is skipped with a warning.'
    state: done
  - id: ac-18
    text: 'The semantic reference says when to use semantic search rather than grep.'
    state: done
  - id: ac-19
    text: 'The semantic reference lists the backend''s settings as `--option` keys, which `--help` does not name, and names no flag that fmql does not have.'
    state: done
  - id: ac-20
    text: 'The semantic reference says that setting a reranker model turns reranking on, and that nothing else forces it.'
    state: done
  - id: ac-21
    text: 'The semantic reference says that dense-only scores are the negated L2 distance and sparse-only scores the negated BM25 score.'
    state: done
  - id: ac-22
    text: 'The semantic reference says that a semantic hit has no snippet.'
    state: done
  - id: ac-23
    text: 'The semantic reference names the rerank candidate count `reranker_top_n`, or `FMQL_RERANKER_TOP_N`, with its default of 50.'
    state: done
  - id: ac-24
    text: 'The semantic reference shows a working pipe from `fmql search ... --format paths` into `fmql update ... -`.'
    state: done
  - id: ac-25
    text: 'Only the two skill folders, WORKSPACE.md and the tests change.'
    state: done
runs:
  - 20261217T234838Z-0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file
---

# Make one fmql agent skill, with semantic search in a reference file, and test its commands

## Goal

fmql has two agent skills, one for fmql and one for its semantic plugin, and both copy the CLI's flags, tables and output shapes, many of which no longer match the CLI. Make one fmql skill, with the semantic details in a reference file. Keep in it what an agent cannot learn from `--help`, leave the rest to `--help`, and test every command it shows, so it cannot drift again.

## Notes

One skill, because fmql-semantic is never used without fmql, and an agent that knows fmql should know its plugins. Write it as the spec skill asks specs to be written: plain, brief sentences, with tables and bold only where they help. The Python filter `is_null` matches only an explicit null, unlike Cypher's `IS NULL`. A command in the test need not run for real: it is enough that fmql accepts its arguments, so the semantic backend need not be installed.

## Decisions

- [x] One fmql skill, with the semantic package's details in a reference file, since fmql-semantic is never used without fmql.
- [x] The skill leaves flags and output shapes to `--help`, rather than keep copies of them that drift.

## Report

- ac-1: The fmql-semantic skill's content (setup, index then search, model pinning, embedded text, settings, ranking modes, rerank, cost caution, combining with other commands) is in `packages/fmql/skills/fmql/references/semantic.md`, corrected against the code, and SKILL.md links it under "Semantic search" (`[references/semantic.md](references/semantic.md)`).
- ac-2: `packages/fmql-semantic/skills/` is deleted (`git rm`); WORKSPACE.md drops its line and its fmql skill line now names `references/semantic.md`.
- ac-3: SKILL.md "Semantic search" says to read the reference when the user wants files by meaning or topic, and to check first with `fmql list-backends` that `semantic` is installed (else install `fmql-semantic`).
- ac-4: The description ends "It also covers semantic search with the fmql-semantic plugin, …" and is 724 characters; `tests/test_skill.py::test_skill_frontmatter_names_its_folder_and_semantic_search` parses the frontmatter with fmql's parser and asserts "semantic search" is in it and it is under 1024 characters (an earlier draft with an unquoted `: ` failed to parse; that test catches it).
- ac-5: `name: fmql` in the folder `skills/fmql`; asserted by the same test (`meta["name"] == SKILL_DIR.name`).
- ac-6: SKILL.md "Start here" says the skill holds only what `--help` does not say, and to run `fmql --help` and `fmql <command> --help` before using a command; the flag tables, the per-format output shapes and the `describe` JSON shape are gone.
- ac-7: `packages/fmql/tests/test_skill.py` extracts every `fmql` command from the shell blocks of SKILL.md and semantic.md (joining continued lines and open quotes, splitting pipes) and parses it with the CLI's own Click parser via `make_context`, without running it; it parses each Cypher query (`query`/`update`/`subgraph` argument, `index --filter`) with `parse_cypher` and compiles it against an empty workspace, and checks `update` has SET/REMOVE and no RETURN. Commands named inline must name real commands and options, and inline `--flags` must exist. 64 tests pass. Run against the old two skills, the same checks report 9 failures (`today()` in WHERE, `fmql index ./vault`, `--sparse-only` and other flags that do not exist). `packages/fmql-semantic/tests/test_skill_reference.py` also checks every `--option KEY=VALUE` in the reference's commands with `resolve_config` (20 tests pass).
- ac-8: Both test files sit in the packages' `tests/` folders, which `make test` runs (`cd packages/fmql && uv run pytest`, `cd packages/fmql-semantic && uv run pytest`). The fmql test only parses commands; the semantic test's index and search go through `litellm.aembedding`, which the package's autouse `patch_litellm` fixture replaces with the fake provider, so neither needs the network.
- ac-9: SKILL.md "When to use fmql" lists when to use fmql rather than grep or a script (typed comparisons, many-file edits that keep comments and key order, links, unknown workspaces, topic search) and when grep is enough.
- ac-10: SKILL.md "Start here": "On a workspace you do not know, run `fmql describe` first."
- ac-11: SKILL.md "Query": "Comparisons never convert types. … A file with `priority: high` or `priority: "3"` is left out of the result, without an error." Checked by running: `t.x > 2` over `x: 3` and `x: high` returned only the number.
- ac-12: SKILL.md "Edit": "Preview every edit with `--dry-run`, read the diff, then apply the same command with `--yes`", with the pair of commands; every other `update` example uses `--dry-run`.
- ac-13: SKILL.md "Edit": without `--yes` and without a terminal the edit stops with `no terminal for confirmation; use --yes` and writes nothing. Checked by running `fmql update` with stdin from /dev/null: it printed that error and `aborted.`, and the file was unchanged.
- ac-14: SKILL.md "Follow links" has the resolver table (`path`, `uuid`, `slug`, `id`), `--resolver` and the WORKSPACE.md `fmql:` keys, then explains `--follow` (with `--depth`, `--direction reverse`, `--include-origin`, `fmql subgraph`) and MATCH patterns (`*`, `*1..3`, cycles), with examples the test parses.
- ac-15: SKILL.md "Query": "`IS NULL` matches a field that is missing or null. `IS EMPTY` matches one that is missing, null or empty". Checked by running over `x: null`, no `x` and `x: []`: `IS NULL` returned the first two, `IS EMPTY` all three. The Python section notes `is_null` matches only an explicit null.
- ac-16: Every date comparison in the skill and reference uses `today+0d` or `today-30d`; SKILL.md says to compare dates only with relative dates, that `today()` and a bare date do not parse, and that a quoted date is a string (checked: `t.due < "2021-01-01"` matched only the file whose `due` is a string). The test parses each query.
- ac-17: SKILL.md "Other things to know": a file whose frontmatter does not parse is skipped, with the warning `skipped <path>: invalid YAML frontmatter` (seen when running over a file with `x: [1`).
- ac-18: semantic.md "When to use it": use semantic search for a topic or idea, when the user's words may not be in the files, or for the few best hits for an LLM; grep for a known string, name or error code; `fmql query` for frontmatter fields.
- ac-19: semantic.md "Settings" lists all 16 backend keys as `--option KEY=VALUE` keys, says `--help` does not name them, and gives each one's commands, variable and default. `test_skill_reference.py::test_settings_table_lists_every_key` asserts the keys equal `_BUILD_KEYS | _QUERY_KEYS`, and `test_setting_matches_the_backend` checks each row's commands, variable and int/bool default against `config.py`; `test_skill.py` asserts every command and inline flag exists (the old reference failed on `--sparse-only` and others). Mutating `reranker_top_n` to `rerank_top_n`, or its default to 40, fails these tests.
- ac-20: semantic.md "Reranking": "Setting a reranker model … turns reranking on for every hybrid search. Nothing else forces it: there is no flag or key that turns it on without a model." Matches `backend.query` (`cfg.reranker_model and not cfg.rerank_disabled`).
- ac-21: semantic.md "How search ranks": `dense_only=true` scores are "the negated L2 distance", `sparse_only=true` scores "the negated BM25 score" (`dense.py` returns `-distance` over a default-metric `vec0` table, `sparse.py` returns `-bm25`).
- ac-22: semantic.md: "A semantic hit has no snippet: in `--format json` its `snippet` is null." Seen when running a semantic search with the fake provider: `"snippet": null`.
- ac-23: The settings table row `reranker_top_n` | `FMQL_RERANKER_TOP_N` | search | 50; the default is checked against `Config().reranker_top_n` by `test_setting_matches_the_backend[reranker_top_n]`.
- ac-24: semantic.md shows `fmql search "migration strategy" --backend semantic -w ./notes -k 5 --format paths | fmql update '…' - -w ./notes --dry-run`. `test_skill_reference.py::test_search_to_update_pipe_runs` runs the reference's own index command and this pipe, as written, on 8 notes with the fake provider, and asserts the diff names exactly the search hits and nothing is written.
- ac-25: `git status` shows only `packages/fmql/skills/fmql/` (SKILL.md, references/semantic.md), the deleted `packages/fmql-semantic/skills/`, WORKSPACE.md, the two new test files and this task file's criteria and Report. No ADR was added, since this criterion allows no other change; the design choices are the task's Decisions.
