---
$schema: wanda-ide/spec/1
id: '0042'
title: 'Say in the fmql README and skill that a WHERE cannot compare a field with a fixed date'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: ['0008', '0009']
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The README''s list of WHERE values no longer names ISO dates such as `2026-05-01`.'
    state: open
  - id: ac-2
    text: 'The README says that a date field can be compared only with a relative date, such as `today+0d`.'
    state: open
  - id: ac-3
    text: 'The fmql skill says the same about dates as the README.'
    state: open
  - id: ac-4
    text: 'Only the README and the fmql skill change.'
    state: open
---

# Say in the fmql README and skill that a WHERE cannot compare a field with a fixed date

## Goal

The README and the fmql skill say a WHERE can compare a field with an ISO date, but Cypher in fmql has no date value: `2026-05-01` does not parse, and `"2026-05-01"` never equals a date. Say what works.

## Decisions

- [ ] The README follows the code and drops ISO dates. Adding date values to fmql's Cypher would be a spec of its own.
