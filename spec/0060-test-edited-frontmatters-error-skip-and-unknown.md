---
$schema: wanda-ide/spec/2
id: 60
title: Test edited_frontmatter's error, skip and unknown-packet rules directly
status: done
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
    state: done
description: ADR 0032's rules for dropping failed packets are untested, so a change could show values that never get written and no test would fail. Test them directly.
batch: debt-core
runs:
  - 20261218T193304Z-batch-debt-core-0052
---

# Test edited_frontmatter's error, skip and unknown-packet rules directly

## Goal

Pay off the tech debt the review of 0044-make-return-after-set-show-the-values-after-the-write left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0044.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: New tests on `EditPlan.edited_frontmatter()` in `tests/test_edits_plan.py`: `test_edited_frontmatter_leaves_out_a_packet_whose_edit_errors` (toggle on two packets, the non-bool one is absent), `test_edited_frontmatter_leaves_out_a_packet_whose_later_op_errors` (set then failing toggle: the packet is absent, the other present), `test_edited_frontmatter_applies_a_packets_ops_in_order` (set, append, rename on two packets, in order; nothing written) and `test_edited_frontmatter_raises_for_a_packet_not_in_the_workspace` (EditError 'packet not in workspace: gone.md'). The ordering test found a bug. `set` stored the op's own list in the frontmatter and a later `append` changed it in place, so the second packet got `['z', 'w', 'w']` and the plan itself was altered. `_apply_op` now deep-copies the values of `set` and `append` (edits.py). The test failed before that fix and passes after it; the 400+ tests selected by `-k "plan or edit or set or append or update or rename or toggle or keys or key or resolver or subgraph"` pass.
