---
$schema: wanda-ide/spec/2
id: 65
title: Test that an edit keeps hand-written number and timestamp text byte for byte
status: done
priority: 2
tags:
  - tech-debt
from:
  - 0052-document-and-test-key-links-reject-conflicting
  - 0055-make-the-round-trip-property-test-cover-hand
  - 0057-make-resolvers-docs-help-and-tests-match-the-codes
  - 0060-test-edited-frontmatters-error-skip-and-unknown
  - 0063-test-that-the-n-n-hop-range-returns-only-pairs
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: 'No test pins that an edit keeps hand-written number and timestamp text (packages/fmql/src/fmql/yaml_io.py:85). What is wrong: Nothing tests that the source text survives the deep copy every edit makes. With the three lines in `_TimeStamp.copy_of` that copy the source removed, an edit that sets `x` writes an untouched `ts: 2024-01-01t10:00:00.5` back as `2024-01-01T10:00:00.500000`, yet about 400 yaml, edit and property tests still pass. The round-trip property only parses and writes back, with no copy, and the edit property (`test_setting_a_new_key_keeps_the_body_and_every_other_key`) draws only writer-made frontmatter and compares values, not bytes. Why it matters: Task 0055 exists because every edit writes the whole frontmatter again, and ADR 0035 states as a consequence that an edit keeps every hand-written number and timestamp in its untouched fields. That path is unguarded, so the bug this task fixes can come back with a green suite. What to do: A test edits one field of a file whose other fields are written by hand (`+12`, `-.Inf`, `2024-01-01t10:00:00.5`, `2024-01-01 10:00:00`), either through `plan_set(...).apply` or by running the edit property over `hand_written()`. It asserts that those lines are byte-identical on disk afterwards, and it fails when `copy_of` stops copying the source.'
    state: done
  - id: ac-2
    text: "Subgraph MATCH test cannot tell 'never --resolver' from 'default' (packages/fmql/tests/cli/test_subgraph_cmd.py:370). What is wrong: `test_subgraph_resolver_does_not_reach_a_match_relation` uses `write_parent_bound_ws`, where `parent` is bound to `uuid`. A binding wins over a default resolver as well, so the test passes if `cmd_subgraph` passes `--resolver` to MATCH as the default resolver (checked: with `Workspace(..., default_resolver=resolver)` in subgraph, all subgraph tests pass). On an unbound workspace the two differ: the real code seeds nothing, the changed one seeds `c.md`. The README example at README.md:441 uses the same bound case, so it does not show the 'never' either. Why it matters: The README states that a MATCH relation on `fmql subgraph` never uses `--resolver`, and this test is presented as pinning that. A change that makes subgraph treat `--resolver` as the MATCH default would contradict the README with no failing test. What to do: A CLI test runs `fmql subgraph 'MATCH (a)-[:parent]->(b) RETURN b' --follow parent --resolver slug` on a workspace with no binding for `parent`, where slug would find a target and path would not. It asserts that nothing is seeded, so it fails if `--resolver` reaches the MATCH. The README example uses that unbound case, or one that only the 'never' rule explains."
    state: done
  - id: ac-3
    text: "ADRs 0025 and 0035 misdescribe the property generators (docs/decisions/0025-property-tests-run-a-fixed-profile.md:24). What is wrong: ADR 0025 still says the documents' mapping is written by the round-trip writer, while the hand-written YAML belongs to the readers test alone; the round-trip property now also draws hand-written frontmatter. Its Consequences still speak of 'the expected failure' when seven are now kept. ADR 0035 (line 23) says the hand-written generator writes 'no null, list or mapping as a list item', but `KEPT_LIST_ITEMS` writes empty `[]` and `{}` items. Why it matters: The ADRs are the project's standing record of how the property tests work; a reader who checks them against `test_properties.py` finds them disagreeing with the code. What to do: ADR 0025 says the round-trip property builds frontmatter both from the writer's output and from hand-written values (ADR 0035), and speaks of the kept expected failures in the plural. ADR 0035 says the generator writes no null and no non-empty list or mapping as a list item."
    state: done
description: Every edit rewrites the frontmatter, yet no test catches an untouched number or timestamp being rewritten on disk. Also add a subgraph --resolver test and correct ADRs 0025 and 0035.
runs:
  - 20261218T205059Z-0065-test-that-an-edit-keeps-hand-written-number-and
  - 20261218T205754Z-0065-test-that-an-edit-keeps-hand-written-number-and
---

# Test that an edit keeps hand-written number and timestamp text byte for byte

## Goal

Pay off the tech debt the review of batch-debt-core-0052 (0052-document-and-test-key-links-reject-conflicting, 0055-make-the-round-trip-property-test-cover-hand, 0057-make-resolvers-docs-help-and-tests-match-the-codes, 0060-test-edited-frontmatters-error-skip-and-unknown, 0063-test-that-the-n-n-hop-range-returns-only-pairs) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/batch-debt-core-0052.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-2 of `reviews/batch-debt-core-0052.md`; the reviewer answered yes to: introduced, own-code.
- ac-3: review-3 of `reviews/batch-debt-core-0052.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Added `test_set_keeps_hand_written_numbers_and_timestamps` (packages/fmql/tests/test_edits_roundtrip.py). It runs `plan_set(ws, ["x.md"], x=1).apply` on a file with `n: +12`, `low: -.Inf`, `ts: 2024-01-01t10:00:00.5` and `plain: 2024-01-01 10:00:00`, and asserts that the whole file on disk is those lines byte for byte plus `x: 1`. It passes. With the three source-copy lines removed from `_TimeStamp.copy_of` (and `__pycache__` cleared) it fails: `ts` is written as `2024-01-01T10:00:00.500000`. yaml_io.py was restored afterwards, with no diff.
- ac-2: Added `test_subgraph_resolver_is_not_a_match_default` (packages/fmql/tests/cli/test_subgraph_cmd.py). It runs `fmql subgraph 'MATCH (a)-[:parent]->(b) RETURN b' --follow parent --resolver slug` on a workspace with no WORKSPACE.md and so no binding (`b.md` has `parent: shared`, `c.md` has `slug: shared`, there is no `shared.md`), and asserts `{"nodes": [], "edges": []}`. It passes. With `cmd_subgraph` changed to pass `default_resolver=resolver_by_name(resolver)` to `Workspace`, it fails with `nodes: [{'id': 'c.md'}]`, while the old bound test still passes. The code was restored, with no diff. The README example (packages/fmql/README.md, Resolver order) now uses this unbound case, which only the 'never' rule explains.
- ac-3: ADR 0025 now says the round-trip property also draws hand-written frontmatter (ADR 0035), so it builds its documents both from the writer's output and from hand-written values. Its Consequences now speak of the expected failures in the plural (six on the round-trip property and one CRLF example on the YAML shape test, checked with `grep xfail` in test_properties.py). ADR 0035 now says the generator writes "no null and no non-empty list or mapping as a list item", which matches `KEPT_LIST_ITEMS` (packages/fmql/tests/test_properties.py:178).
