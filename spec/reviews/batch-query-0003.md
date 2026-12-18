---
task: batch-query-0003
verdict: approve
updated: 2026-12-18
reviews: 2
reviewed: 3a05ef6b354819a65600ef6ee4298eed70231e8e
ac:
  - id: review-1
    text: 'Third copy of the fake indexed backend in test_search.py (packages/fmql/tests/test_search.py:166). What is wrong: The new `fake_index` fixture defines the same fake indexed backend (parse_location, default_location, build, query, info, and the patch of `registry._cache`) that `test_query_search_indexed_with_default_location` still defines inline. One file now holds three near-identical copies of that class. Why it matters: The copies can drift apart, and the file is longer than it needs to be. The fixture already records the location and the calls to `default_location`, which is all the old test checks. What to do: `test_query_search_indexed_with_default_location` uses the `fake_index` fixture: it sets the hit to a.md and asserts that the location queried ends with `.fmql/fake` and that `default_asked == 1`. Its own class and its manual `registry.clear_cache()` go. Only the without-location test, whose `default_location` returns None, keeps an inline fake.'
    state: done
    from: review
    checks:
      - introduced
      - simplifies
      - own-code
    class: simplification
    action: fix-now
    round: 1
  - id: review-2
    text: "Prompt message assertion only reads back the fake's own default (packages/fmql/tests/test_query_edits.py:20). What is wrong: `_FakePrompt.__call__` copies the real prompt's default message as its own default. `test_apply_without_confirm_fn_asks_once_through_cli_prompt` (line 140) asserts that string, but `apply()` calls `confirm_prompt()` with no argument, so the recorded message is just the fake's copy. Why it matters: The test reads as if it pins the message the CLI prompt shows, yet it still passes if the real default in `fmql.cli._run.confirm_prompt` changes. The copied literal is also one more copy to keep in step. What to do: The fake has no default message of its own and records the arguments it is called with. The test asserts exactly one call with no arguments, which is what `apply()` really passes."
    state: done
    from: review
    checks:
      - introduced
      - simplifies
      - own-code
    class: simplification
    action: fix-now
    round: 1
  - id: review-3
    text: 'Older relative-date tests still read the real clock twice (packages/fmql/tests/test_dates.py:15). What is wrong: `test_resolve_plain_today`, `test_resolve_yesterday_tomorrow`, `test_resolve_offset_days` and `test_resolve_offset_weeks` compare `resolve_sentinel(...)` with a second, separate call to the real `today()`. Why it matters: A run that crosses local midnight between the two reads fails. The `frozen_clock` fixture this change adds in the same file would pin these tests to a fixed date. What to do: Those four tests use `frozen_clock` and compare with fixed dates. Only `test_today_is_date` and `test_now_is_datetime_like`, which test the clock functions themselves, read the real clock.'
    state: debt
    from: review
    checks: []
    priority: 3
    class: nit
    action: file
    round: 1
---

# Review of batch-query-0003

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report

- review-1: `test_query_search_indexed_with_default_location` (tests/test_search.py) now uses the `fake_index` fixture, sets the hit to a.md, and asserts the queried location ends with `.fmql/fake` and `default_asked == 1`. Its own fake class and `registry.clear_cache()` are gone; only the without-location test keeps an inline fake. Checked with `pytest` on that test and on the without-location test: both pass.
- review-2: `_FakePrompt.__call__` in tests/test_query_edits.py has no default message; it records `(args, kwargs)`. `test_apply_without_confirm_fn_asks_once_through_cli_prompt` asserts `prompt.calls == [((), {})]`, i.e. one call with no arguments. Checked with `pytest` on that test and two other tests that use the fake: all pass; `make format` left the files unchanged.
