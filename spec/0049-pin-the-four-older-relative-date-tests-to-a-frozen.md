---
$schema: wanda-ide/spec/2
id: 49
title: Pin the four older relative-date tests to a frozen clock with fixed dates
status: done
priority: 3
tags:
  - tech-debt
from:
  - 0003-test-renaming-and-toggling-fields-through-a-query-and-confirming-the-edit
  - 0024-test-expression-tree-filters-sorting-by-several-keys-and-the-gte-lte-and-not-operators
  - 0025-test-relative-dates-in-seconds-minutes-and-hours
  - 0026-test-that-a-search-narrows-a-query-and-keeps-its-order
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: 'Older relative-date tests still read the real clock twice (packages/fmql/tests/test_dates.py:15). What is wrong: `test_resolve_plain_today`, `test_resolve_yesterday_tomorrow`, `test_resolve_offset_days` and `test_resolve_offset_weeks` compare `resolve_sentinel(...)` with a second, separate call to the real `today()`. Why it matters: A run that crosses local midnight between the two reads fails. The `frozen_clock` fixture this change adds in the same file would pin these tests to a fixed date. What to do: Those four tests use `frozen_clock` and compare with fixed dates. Only `test_today_is_date` and `test_now_is_datetime_like`, which test the clock functions themselves, read the real clock.'
    state: done
description: Comparing against a second real-clock read makes a run that crosses local midnight fail. Only the two clock-function tests should read the real clock.
runs:
  - 20261218T004005Z-0049-pin-the-four-older-relative-date-tests-to-a-frozen
---

# Pin the four older relative-date tests to a frozen clock with fixed dates

## Goal

Pay off the tech debt the review of batch-query-0003 (0003-test-renaming-and-toggling-fields-through-a-query-and-confirming-the-edit, 0024-test-expression-tree-filters-sorting-by-several-keys-and-the-gte-lte-and-not-operators, 0025-test-relative-dates-in-seconds-minutes-and-hours, 0026-test-that-a-search-narrows-a-query-and-keeps-its-order) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-3 of `reviews/batch-query-0003.md`; the reviewer answered yes to: none.
- Filed by the harness, when the task landed.

## Report

- ac-1: The four tests in packages/fmql/tests/test_dates.py now take `frozen_clock` and compare with fixed dates (frozen date 2026-03-14); only `test_today_is_date` and `test_now_is_datetime_like` read the real clock. Ran `pytest packages/fmql/tests/test_dates.py`: 12 passed; `make format` run.
