---
$schema: wanda-ide/spec/1
id: '0025'
title: 'Test relative dates in seconds, minutes and hours'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'With the clock frozen, a test resolves `now+30s`, `now-5m`, `now+2h` and `now-1d` to the frozen time moved by that much.'
    state: done
  - id: ac-2
    text: 'With the clock frozen, a test resolves `today+1h` to one hour after midnight UTC of the local date.'
    state: done
  - id: ac-3
    text: 'No test reads the real clock.'
    state: done
  - id: ac-4
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000908Z-batch-query-0003
---

# Test relative dates in seconds, minutes and hours

## Goal

Relative dates are tested only in days and weeks from today. Pin the other units, and dates relative to now.

## Notes

`today+1h` landing on midnight UTC of the local date may be a bug. Pin it as it is, and say so in a comment in the test.

## Report

- ac-1: `packages/fmql/tests/test_dates.py::test_resolve_now_offsets`, run for `now+30s`, `now-5m`, `now+2h` and `now-1d` with the `frozen_clock` fixture, finds each resolved to the frozen time (01:30:15 at +05:00) moved by that much, with the same UTC offset. Ran by node id with `uv run pytest` (40 cases passed).
- ac-2: `test_dates.py::test_resolve_today_plus_hours_counts_from_midnight_utc_of_local_date` freezes the clock at 01:30 on 14 March, local time at +05:00, which is 13 March in UTC. It finds `today+1h` resolved to 01:00 UTC on 14 March. A comment in the test says this may be a bug: one hour after local midnight would be 20:00 UTC on 13 March. Ran by node id with `uv run pytest` (40 cases passed).
- ac-3: Neither test this task adds reads the real clock. Both use the `frozen_clock` fixture, which replaces `fmql.dates.now` and `fmql.dates.today`, the only two functions through which `resolve_sentinel` reads the clock. Their results are checked against fixed values, so a run on any day or in any time zone gives the same results. The tests that were already in `test_dates.py` are unchanged.
- ac-4: `git status` shows only `packages/fmql/tests/test_dates.py` for this task, besides this task file.
