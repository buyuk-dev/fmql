---
$schema: wanda-ide/spec/2
id: 50
title: Document *n hops, refuse *..0 and test backticks inside Cypher strings
status: done
priority: 2
tags:
  - tech-debt
from:
  - 0004-test-cyphers-comparisons-and-its-star-n-and-star-dot-dot-b-path-lengths
  - 0027-test-that-cypher-refuses-every-construct-it-does-not-support
  - 0028-let-a-quoted-string-in-a-cypher-query-hold-a-keyword
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Docs omit that *n means one to n hops (packages/fmql/README.md:317). What is wrong: The README's \"Cypher subset — divergences from Neo4j\" table does not list that fmql reads `*n` as one to n hops (the same as `*1..n`), while Neo4j reads it as exactly n hops. The README syntax block shows only `*` and `*1..5`. Task 0004 records the difference only in a test comment in `tests/test_cypher_bounds.py`. Why it matters: The table exists so that habits from Neo4j do not become silent traps. A user who writes `*3` to get exactly three hops silently gets rows for one, two and three hops, with no error. What to do: The divergences table in packages/fmql/README.md (and the root README, which is a symlink to it) has a row for `*n`: Neo4j reads it as exactly n hops, fmql as one to n hops, like `*1..n`. That row points to `*n..n` for exactly n hops."
    state: done
  - id: ac-2
    text: "*..0 is accepted while *0 is refused (packages/fmql/src/fmql/cypher/compile.py:202). What is wrong: `range_max` refuses `*0` with `CypherError(\"invalid range *0\")`, but `range_upper_only` has no such check. So `*..0` builds the same empty range (1, 0) and silently matches no rows. `test_star_dot_dot_zero_returns_no_rows` pins this behaviour. Why it matters: Two spellings of the same empty range behave differently: one is a clear error, the other an empty result that looks like 'no matches'. A typo or a computed upper bound of 0 goes unnoticed. What to do: `*..0` (any `*..b` with b < 1) raises `CypherError(\"invalid range *..0\")`, as `*0` does, and the test that pins today's behaviour checks that error instead."
    state: done
  - id: ac-3
    text: 'No test that a backtick in a string opens no name (packages/fmql/tests/test_cypher.py:213). What is wrong: ADR 0021 says the single left-to-right pass means both that a `"` inside a backtick name does not open a string and that a backtick inside a `"..."` string does not open a name. `test_construct_outside_quoted_text_still_refused` covers only the first. No case has a backtick inside a string followed by an unsupported keyword outside it. Why it matters: If `_blank_quoted` were changed to blank backtick names before strings (two passes), a query such as ``MATCH (n) WHERE n.title = "a`b" WITH n RETURN n.`c` `` would have its `WITH` hidden and would no longer be refused, and no test would fail. What to do: `test_construct_outside_quoted_text_still_refused` has a case where a `"..."` string holds a backtick and a later backtick name closes the span, with `WITH` between them outside the quotes. That case expects the message "WITH is not supported in fmql cypher subset".'
    state: done
description: 'Neo4j habits become silent traps: fmql reads *3 as one to three hops, and *..0 quietly matches no rows where *0 is refused. Also a missing test for backticks in strings.'
runs:
  - 20261218T004005Z-0050-document-n-hops-refuse-0-and-test-backticks-inside
---

# Document *n hops, refuse *..0 and test backticks inside Cypher strings

## Goal

Pay off the tech debt the review of batch-cypher-0004 (0004-test-cyphers-comparisons-and-its-star-n-and-star-dot-dot-b-path-lengths, 0027-test-that-cypher-refuses-every-construct-it-does-not-support, 0028-let-a-quoted-string-in-a-cypher-query-hold-a-keyword) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/batch-cypher-0004.md`; the reviewer answered yes to: none.
- ac-2: review-2 of `reviews/batch-cypher-0004.md`; the reviewer answered yes to: none.
- ac-3: review-3 of `reviews/batch-cypher-0004.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Added a `-[:f*n]->` row to the divergences table in packages/fmql/README.md (Neo4j: exactly n hops; fmql: one to n, like `*1..n`; `*n..n` for exactly n). The root README is a symlink to it.
- ac-2: `range_upper_only` in packages/fmql/src/fmql/cypher/compile.py now raises `CypherError("invalid range *..{hi}")` for hi < 1. In tests/test_cypher_bounds.py the test pinning the old behaviour is removed and `*..0` joins `test_zero_or_inverted_range_is_error`; that case fails on the old code and passes now.
- ac-3: Added the case `MATCH (n) WHERE n.title = "a`b" WITH n RETURN n.`c`` (expects "WITH is not supported in fmql cypher subset") to `test_construct_outside_quoted_text_still_refused` in tests/test_cypher.py; the run of that test and the bounds test passes (9 passed).
