---
task: batch-debt-core-0052
verdict: approve
updated: 2026-12-18
reviews: 1
reviewed: 0f7df68a6557cd36e05936f1d773e4fffa77fef1
ac:
  - id: review-1
    text: 'No test pins that an edit keeps hand-written number and timestamp text (packages/fmql/src/fmql/yaml_io.py:85). What is wrong: Nothing tests that the source text survives the deep copy every edit makes. With the three lines in `_TimeStamp.copy_of` that copy the source removed, an edit that sets `x` writes an untouched `ts: 2024-01-01t10:00:00.5` back as `2024-01-01T10:00:00.500000`, yet about 400 yaml, edit and property tests still pass. The round-trip property only parses and writes back, with no copy, and the edit property (`test_setting_a_new_key_keeps_the_body_and_every_other_key`) draws only writer-made frontmatter and compares values, not bytes. Why it matters: Task 0055 exists because every edit writes the whole frontmatter again, and ADR 0035 states as a consequence that an edit keeps every hand-written number and timestamp in its untouched fields. That path is unguarded, so the bug this task fixes can come back with a green suite. What to do: A test edits one field of a file whose other fields are written by hand (`+12`, `-.Inf`, `2024-01-01t10:00:00.5`, `2024-01-01 10:00:00`), either through `plan_set(...).apply` or by running the edit property over `hand_written()`. It asserts that those lines are byte-identical on disk afterwards, and it fails when `copy_of` stops copying the source.'
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-2
    text: "Subgraph MATCH test cannot tell 'never --resolver' from 'default' (packages/fmql/tests/cli/test_subgraph_cmd.py:370). What is wrong: `test_subgraph_resolver_does_not_reach_a_match_relation` uses `write_parent_bound_ws`, where `parent` is bound to `uuid`. A binding wins over a default resolver as well, so the test passes if `cmd_subgraph` passes `--resolver` to MATCH as the default resolver (checked: with `Workspace(..., default_resolver=resolver)` in subgraph, all subgraph tests pass). On an unbound workspace the two differ: the real code seeds nothing, the changed one seeds `c.md`. The README example at README.md:441 uses the same bound case, so it does not show the 'never' either. Why it matters: The README states that a MATCH relation on `fmql subgraph` never uses `--resolver`, and this test is presented as pinning that. A change that makes subgraph treat `--resolver` as the MATCH default would contradict the README with no failing test. What to do: A CLI test runs `fmql subgraph 'MATCH (a)-[:parent]->(b) RETURN b' --follow parent --resolver slug` on a workspace with no binding for `parent`, where slug would find a target and path would not. It asserts that nothing is seeded, so it fails if `--resolver` reaches the MATCH. The README example uses that unbound case, or one that only the 'never' rule explains."
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-3
    text: "ADRs 0025 and 0035 misdescribe the property generators (docs/decisions/0025-property-tests-run-a-fixed-profile.md:24). What is wrong: ADR 0025 still says the documents' mapping is written by the round-trip writer, while the hand-written YAML belongs to the readers test alone; the round-trip property now also draws hand-written frontmatter. Its Consequences still speak of 'the expected failure' when seven are now kept. ADR 0035 (line 23) says the hand-written generator writes 'no null, list or mapping as a list item', but `KEPT_LIST_ITEMS` writes empty `[]` and `{}` items. Why it matters: The ADRs are the project's standing record of how the property tests work; a reader who checks them against `test_properties.py` finds them disagreeing with the code. What to do: ADR 0025 says the round-trip property builds frontmatter both from the writer's output and from hand-written values (ADR 0035), and speaks of the kept expected failures in the plural. ADR 0035 says the generator writes no null and no non-empty list or mapping as a list item."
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

# Review of batch-debt-core-0052

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
