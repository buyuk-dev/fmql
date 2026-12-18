---
$schema: wanda-ide/spec/2
id: 63
title: Test that the *n..n hop range returns only pairs exactly n hops apart
status: done
priority: 3
tags:
  - tech-debt
from: 0050-document-n-hops-refuse-0-and-test-backticks-inside
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "README's *n..n advice is not tested (packages/fmql/tests/test_cypher_bounds.py:108). What is wrong: The README row now tells users to write `*n..n` for exactly n hops. No test shows that `*2..2` returns only the two-hop rows, though `*2` and `*..2` are tested. Why it matters: The advice in the divergences table is the only way to get exactly n hops. If `*n..n` stopped working, no test would fail. What to do: Add a test on the chain workspace that `*2..2` returns only the pairs two hops apart, with no one-hop rows."
    state: done
description: The README's divergences table is the only documented way to get exactly n hops, yet no test covers *n..n. Breaking it would pass unnoticed, so add a chain-workspace test.
batch: debt-core
runs:
  - 20261218T193304Z-batch-debt-core-0052
---

# Test that the *n..n hop range returns only pairs exactly n hops apart

## Goal

Pay off the tech debt the review of 0050-document-n-hops-refuse-0-and-test-backticks-inside left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0050.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: New `tests/test_cypher_bounds.py::test_star_n_dot_dot_n_rows_are_exactly_n_hops_apart` on `chain_ws` (a->b->c->d): `*2..2` returns only `(a, c)` and `(b, d)`, with no one-hop rows, and `*3..3` only `(a, d)`. Passes.
