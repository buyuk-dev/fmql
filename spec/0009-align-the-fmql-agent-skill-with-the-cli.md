---
id: '0009'
title: Align the fmql agent skill with the CLI
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: [0008-align-the-fmql-readme-with-the-code]
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'Line 40 names the commands that take `--workspace/-w` (every command but `list-backends`, `version` and `deserialize`), not "every command".'
    state: open
  - id: ac-2
    text: 'The existence operators (lines 78–79) say what Cypher does: `IS NULL` matches a field that is missing or null, and `IS EMPTY` a field that is missing, null, an empty string, an empty list or an empty map.'
    state: open
  - id: ac-3
    text: 'The "Values" line (line 81) names ISO dates (`2026-05-01`) exactly as `packages/fmql/README.md` does once spec `0008-align-the-fmql-readme-with-the-code` has settled its ISO-date decision.'
    state: open
  - id: ac-4
    text: 'The `fmql update` examples at lines 172, 176, 245 and 248 use `today+0d`, not `today()`, and every Cypher query in the skill parses with `fmql.cypher.parse_cypher` (checked with a throwaway script that is not committed).'
    state: open
  - id: ac-5
    text: 'The resolver list under "Traversal" (lines 115–118) includes `id`, which matches an `id` field, int or string.'
    state: open
  - id: ac-6
    text: 'Line 164 gives the shape `fmql describe --format json` prints: one object with `root`, `packet_count`, `files_without_frontmatter` and `fields`, each field an object with `name`, `present_in`, `types` and `top_values` (plus `numeric_*` and `date_*` stats), not `{field, types, sample_values, count}`.'
    state: open
  - id: ac-7
    text: 'The safety model (line 205) and "Gotchas" (line 281) say that without a terminal an edit does not hang: it prints `error: no terminal for confirmation; use --yes` and `aborted.`, writes nothing and exits 2.'
    state: open
  - id: ac-8
    text: '"Gotchas" (line 284) says that a file whose frontmatter does not parse is skipped with a warning on stderr (`UserWarning: skipped <pid>: invalid YAML frontmatter: …`), not silently.'
    state: open
  - id: ac-9
    text: 'Only `packages/fmql/skills/fmql/SKILL.md` changes.'
    state: open
---

# Align the fmql agent skill with the CLI

## Goal

Make `packages/fmql/skills/fmql/SKILL.md`, the instructions coding agents follow to drive `fmql`, say what the CLI does, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`packages/fmql/skills/fmql/SKILL.md`"). Checked by reading the code and by running `.venv/bin/fmql` against a throwaway workspace under `/tmp`.

- **`-w` (ac-1).** `list_backends_cmd` and `version_cmd` (`packages/fmql/src/fmql/cli/cmd_index.py`, `cli/main.py`) and `deserialize_cmd` (`cli/cmd_serialize.py`) take no `--workspace`. The skill lists `list-backends` and `version` in its own command table, right under the sentence.
- **`IS NULL` / `IS EMPTY` (ac-2).** Cypher reads fields through `cypher.expr.packet_field`, which turns a missing field into `None` (ADR 0005); `IS EMPTY` compiles to `not_empty=False` (`filters._not_empty`: missing, `None`, `""`, `[]`, `{}`). Run: `MATCH (t) WHERE t.priority IS NULL RETURN t` returned every packet with no `priority` field. The Python kwarg `is_null` is different (explicit null only) and the skill's operator table (line 304) is right about it.
- **ISO dates (ac-3).** The grammar has no date literal; see spec 0008's Notes and decision. Do this criterion after spec 0008 has landed, so the two documents say the same.
- **`today()` (ac-4).** Run: a `WHERE … < today()` query is a parse error; the grammar accepts the sentinel form `today+0d` (`DATE_OFFSET` in `packages/fmql/src/fmql/cypher/grammar.lark`). `.wanda/architecture/design.md` ("Words that are out of date") lists the same four lines.
- **Resolvers (ac-5).** `packages/fmql/src/fmql/resolvers.py` registers `path`, `uuid`, `slug` and `id`; `--resolver` accepts all four (`cmd_query.py` help text).
- **`describe` JSON (ac-6).** `packages/fmql/src/fmql/describe.py`, `format_json`. Run: `fmql describe -w <ws> --format json --top 2` gave the keys `root, packet_count, files_without_frontmatter, fields`, and each field `name, present_in, types, top_values, numeric_min, numeric_max, numeric_avg, date_min, date_max`.
- **No terminal (ac-7).** `confirm_prompt` in `packages/fmql/src/fmql/cli/_run.py` catches the `OSError` from opening `/dev/tty`, prints the error and returns `False`; `run_plan` then prints `aborted.` and returns 2. Run: `fmql update '<SET query>' -w <ws> < /dev/null` from a shell with no terminal printed both lines and exited 2.
- **Malformed frontmatter (ac-8).** `packages/fmql/src/fmql/workspace.py` line 72 calls `warnings.warn(f"skipped {pid}: …")`. Run: a file with `title: [broken` was reported as `UserWarning: skipped broken.md: invalid YAML frontmatter: …` on stderr.
- The rest was checked and holds: the Cypher patterns, `--follow` options, output formats, the `update` rules, the virtual properties and the Python operator table.
