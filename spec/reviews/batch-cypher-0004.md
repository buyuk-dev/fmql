---
task: batch-cypher-0004
verdict: approve
updated: 2026-12-18
reviews: 1
reviewed: da331b922bfd0c08a20c5b434005b9f05ed199ea
ac:
  - id: review-1
    text: "Docs omit that *n means one to n hops (packages/fmql/README.md:317). What is wrong: The README's \"Cypher subset — divergences from Neo4j\" table does not list that fmql reads `*n` as one to n hops (the same as `*1..n`), while Neo4j reads it as exactly n hops. The README syntax block shows only `*` and `*1..5`. Task 0004 records the difference only in a test comment in `tests/test_cypher_bounds.py`. Why it matters: The table exists so that habits from Neo4j do not become silent traps. A user who writes `*3` to get exactly three hops silently gets rows for one, two and three hops, with no error. What to do: The divergences table in packages/fmql/README.md (and the root README, which is a symlink to it) has a row for `*n`: Neo4j reads it as exactly n hops, fmql as one to n hops, like `*1..n`. That row points to `*n..n` for exactly n hops."
    state: debt
    from: review
    checks: []
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-2
    text: "*..0 is accepted while *0 is refused (packages/fmql/src/fmql/cypher/compile.py:202). What is wrong: `range_max` refuses `*0` with `CypherError(\"invalid range *0\")`, but `range_upper_only` has no such check. So `*..0` builds the same empty range (1, 0) and silently matches no rows. `test_star_dot_dot_zero_returns_no_rows` pins this behaviour. Why it matters: Two spellings of the same empty range behave differently: one is a clear error, the other an empty result that looks like 'no matches'. A typo or a computed upper bound of 0 goes unnoticed. What to do: `*..0` (any `*..b` with b < 1) raises `CypherError(\"invalid range *..0\")`, as `*0` does, and the test that pins today's behaviour checks that error instead."
    state: debt
    from: review
    checks: []
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-3
    text: 'No test that a backtick in a string opens no name (packages/fmql/tests/test_cypher.py:213). What is wrong: ADR 0021 says the single left-to-right pass means both that a `"` inside a backtick name does not open a string and that a backtick inside a `"..."` string does not open a name. `test_construct_outside_quoted_text_still_refused` covers only the first. No case has a backtick inside a string followed by an unsupported keyword outside it. Why it matters: If `_blank_quoted` were changed to blank backtick names before strings (two passes), a query such as ``MATCH (n) WHERE n.title = "a`b" WITH n RETURN n.`c` `` would have its `WITH` hidden and would no longer be refused, and no test would fail. What to do: `test_construct_outside_quoted_text_still_refused` has a case where a `"..."` string holds a backtick and a later backtick name closes the span, with `WITH` between them outside the quotes. That case expects the message "WITH is not supported in fmql cypher subset".'
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
---

# Review of batch-cypher-0004

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
