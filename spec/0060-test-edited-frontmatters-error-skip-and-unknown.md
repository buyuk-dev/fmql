---
$schema: wanda-ide/spec/2
id: 60
title: Test edited_frontmatter's error, skip and unknown-packet rules directly
status: todo
priority: 3
tags:
  - tech-debt
from: 0044-make-return-after-set-show-the-values-after-the-write
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "edited_frontmatter has no direct test for its error and skip rules (packages/fmql/tests/test_edits_plan.py). What is wrong: No test calls EditPlan.edited_frontmatter() directly. Nothing covers a packet whose ops error being left out of the result, as the docstring and ADR 0032 state. Nothing covers the 'packet not in workspace' EditError, a packet with several ops, or a multi-packet plan. The only checks go through a Cypher query where every edit succeeds. Why it matters: Rules the ADR states are unpinned. A later change to _apply_ops_to_map or to the skip rule could make a failing packet show values that will never be written, and no test would fail. What to do: Add tests on EditPlan.edited_frontmatter() showing that a packet whose op errors is absent while the others are present, that several ops on one packet are applied in order, and that an unknown packet raises EditError."
    state: open
description: ADR 0032's rules for dropping failed packets are untested, so a change could show values that never get written and no test would fail. Test them directly.
batch: debt-core
---

# Test edited_frontmatter's error, skip and unknown-packet rules directly

## Goal

Pay off the tech debt the review of 0044-make-return-after-set-show-the-values-after-the-write left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0044.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.
