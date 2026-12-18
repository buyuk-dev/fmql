---
$schema: wanda-ide/spec/1
id: '0042'
title: 'Say in the fmql README and skill that a WHERE cannot compare a field with a fixed date'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: ['0008', '0009']
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The README''s list of WHERE values no longer names ISO dates such as `2026-05-01`.'
    state: done
  - id: ac-2
    text: 'The README says that a date field can be compared only with a relative date, such as `today+0d`.'
    state: done
  - id: ac-3
    text: 'The fmql skill says the same about dates as the README.'
    state: done
  - id: ac-4
    text: 'Only the README and the fmql skill change.'
    state: done
runs:
  - 20261218T004005Z-0042-say-in-the-fmql-readme-and-skill-that-a-where-cannot-compare-a-field-with-a-fixed-date
---

# Say in the fmql README and skill that a WHERE cannot compare a field with a fixed date

## Goal

The README and the fmql skill say a WHERE can compare a field with an ISO date, but Cypher in fmql has no date value: `2026-05-01` does not parse, and `"2026-05-01"` never equals a date. Say what works.

## Decisions

- [x] The README follows the code and drops ISO dates. Adding date values to fmql's Cypher would be a spec of its own.

## Report

- ac-1: `packages/fmql/README.md`: the WHERE "Values:" line no longer lists ISO dates; it names quoted strings, numbers, booleans, `null` and the date sentinels. `2026-05-01` now appears only in the note under the list that says it does not parse (`grep -n '2026-05-01' packages/fmql/README.md`).
- ac-2: `packages/fmql/README.md`, the paragraph after the `null` paragraph: "A date field, such as `due: 2026-12-01`, can be compared only with a relative date that has a `d` or `w` offset, such as `today+0d`." Run with `uv run fmql query` in a temp workspace holding `due: 2020-01-01`: `t.due < today+0d`, `today-7d` and `today+1w` match the file; `t.due < today+1h` matches nothing; `t.due = 2026-05-01` fails to parse; `t.due = "2020-01-01"` matches nothing.
- ac-3: `packages/fmql/skills/fmql/SKILL.md` line 47 (the "Dates" bullet) already says the same as the README, so it is unchanged: dates compare only with relative dates, the offset is required, `today` with a `d` or `w` offset gives a date, `today()` and a bare date such as `2026-05-01` do not parse, and a quoted date is a string that never matches a date value.
- ac-4: `git status` and `git diff --stat` show `packages/fmql/README.md` as the only changed file outside `spec/`; the skill is untouched. `make format` left all 162 files unchanged. No test reads the README's prose, so no test was run.
