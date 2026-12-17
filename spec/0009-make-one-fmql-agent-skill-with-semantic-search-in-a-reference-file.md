---
$schema: wanda-ide/spec/1
id: '0009'
title: 'Make one fmql agent skill, with semantic search in a reference file, and test its commands'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The fmql skill holds what the fmql-semantic skill taught, in `references/semantic.md`, linked from SKILL.md.'
    state: open
  - id: ac-2
    text: 'The fmql-semantic package no longer has a skill of its own, and WORKSPACE.md no longer lists one.'
    state: open
  - id: ac-3
    text: 'The skill tells the agent to read the semantic reference when semantic search is wanted, and to check with `fmql list-backends` that the semantic backend is installed.'
    state: open
  - id: ac-4
    text: 'The skill''s description says it also covers semantic search, and stays under 1024 characters.'
    state: open
  - id: ac-5
    text: 'The skill keeps a `name` that matches its folder.'
    state: open
  - id: ac-6
    text: 'The skill leaves flag lists and output shapes to `fmql <command> --help`, and tells the agent to read it.'
    state: open
  - id: ac-7
    text: 'A test finds that fmql accepts the arguments of every `fmql` command in the skill and its reference, and that every Cypher query in them parses.'
    state: open
  - id: ac-8
    text: 'That test runs in `make test` and needs no network.'
    state: open
  - id: ac-9
    text: 'The skill says when to use fmql rather than grep or a script.'
    state: open
  - id: ac-10
    text: 'The skill says to run `fmql describe` first on a workspace it does not know.'
    state: open
  - id: ac-11
    text: 'The skill says that comparisons never convert types, so a value of another type is left out of the result without an error.'
    state: open
  - id: ac-12
    text: 'The skill says to preview every edit with `--dry-run` before applying it with `--yes`.'
    state: open
  - id: ac-13
    text: 'The skill says that without `--yes` and without a terminal, an edit stops with an error and writes nothing.'
    state: open
  - id: ac-14
    text: 'The skill explains following references with `--follow` and with MATCH patterns, and names the resolvers `path`, `uuid`, `slug` and `id`.'
    state: open
  - id: ac-15
    text: 'The skill says that `IS NULL` matches a field that is missing or null, and `IS EMPTY` one that is missing, null or empty.'
    state: open
  - id: ac-16
    text: 'The skill compares dates only with relative dates such as `today+0d`.'
    state: open
  - id: ac-17
    text: 'The skill says that a file whose frontmatter does not parse is skipped with a warning.'
    state: open
  - id: ac-18
    text: 'The semantic reference says when to use semantic search rather than grep.'
    state: open
  - id: ac-19
    text: 'The semantic reference lists the backend''s settings as `--option` keys, which `--help` does not name, and names no flag that fmql does not have.'
    state: open
  - id: ac-20
    text: 'The semantic reference says that setting a reranker model turns reranking on, and that nothing else forces it.'
    state: open
  - id: ac-21
    text: 'The semantic reference says that dense-only scores are the negated L2 distance and sparse-only scores the negated BM25 score.'
    state: open
  - id: ac-22
    text: 'The semantic reference says that a semantic hit has no snippet.'
    state: open
  - id: ac-23
    text: 'The semantic reference names the rerank candidate count `reranker_top_n`, or `FMQL_RERANKER_TOP_N`, with its default of 50.'
    state: open
  - id: ac-24
    text: 'The semantic reference shows a working pipe from `fmql search ... --format paths` into `fmql update ... -`.'
    state: open
  - id: ac-25
    text: 'Only the two skill folders, WORKSPACE.md and the tests change.'
    state: open
---

# Make one fmql agent skill, with semantic search in a reference file, and test its commands

## Goal

fmql has two agent skills, one for fmql and one for its semantic plugin, and both copy the CLI's flags, tables and output shapes, many of which no longer match the CLI. Make one fmql skill, with the semantic details in a reference file. Keep in it what an agent cannot learn from `--help`, leave the rest to `--help`, and test every command it shows, so it cannot drift again.

## Notes

One skill, because fmql-semantic is never used without fmql, and an agent that knows fmql should know its plugins. Write it as the spec skill asks specs to be written: plain, brief sentences, with tables and bold only where they help. The Python filter `is_null` matches only an explicit null, unlike Cypher's `IS NULL`. A command in the test need not run for real: it is enough that fmql accepts its arguments, so the semantic backend need not be installed.

## Decisions

- [x] One fmql skill, with the semantic package's details in a reference file, since fmql-semantic is never used without fmql.
- [x] The skill leaves flags and output shapes to `--help`, rather than keep copies of them that drift.
