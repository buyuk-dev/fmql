---
$schema: wanda-ide/spec/2
id: 68
title: Fix the KEPT_LIST_ITEMS comment so it matches the code and ADR 0035
status: todo
priority: 3
tags:
  - tech-debt
from: 0065-test-that-an-edit-keeps-hand-written-number-and
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Generator comment contradicts KEPT_LIST_ITEMS (packages/fmql/tests/test_properties.py:166). What is wrong: The comment above `KEPT_LIST_ITEMS` says the writer respells a list item that is a null, a list or a mapping, 'so a list holds none', but `KEPT_LIST_ITEMS` (line 178) writes empty `[]` and `{}` list items. ADR 0035 was corrected to 'no null and no non-empty list or mapping as a list item' in this change, so the comment now disagrees with both the code and the ADR. Why it matters: This is the same misdescription ac-3 fixed in ADR 0035, left in the comment right above the generator, where someone changing the generator reads it first. What to do: The comment says the writer respells a null and a non-empty list or mapping as a list item, so the generator's list items hold no null and no non-empty list or mapping, only kept scalars and empty `[]` and `{}`, matching ADR 0035."
    state: open
description: The comment above KEPT_LIST_ITEMS says the writer respells any null, list or mapping list item, but the code keeps empty [] and {}. It contradicts both ADR 0035 and the code.
---

# Fix the KEPT_LIST_ITEMS comment so it matches the code and ADR 0035

## Goal

Pay off the tech debt the review of 0065-test-that-an-edit-keeps-hand-written-number-and left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0065.md`; the reviewer answered yes to: none.
- Filed by the harness, when the task landed.
