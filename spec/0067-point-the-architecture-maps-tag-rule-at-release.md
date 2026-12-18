---
$schema: wanda-ide/spec/2
id: 67
title: Point the architecture map's tag rule at release step 6
status: todo
priority: 2
tags:
  - tech-debt
from: 0064-move-the-fmql-first-release-check-into-the-ordered
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Architecture map cites docs/monorepo.md step 5 for the tag rule (.wanda/architecture/infrastructure.md:326). What is wrong: The bullet says `docs/monorepo.md` step 5 requires tag rulesets to match the core-v*/semantic-v* convention. After this change step 5 is 'Merge the branch to main'; the tag step is now step 6. The task report's claim that no stale step reference is left is wrong. Why it matters: The architecture map is one of the documents agents read to learn the release flow, and a pointer to the wrong step sends them to the merge step for the tag rule. What to do: Change 'step 5' to 'step 6' in that bullet, the step that creates and pushes the tag."
    state: open
  - id: ac-2
    text: "uv.lock fmql bump is outside task 0064 and unexplained (uv.lock:589). What is wrong: The diff changes the workspace's fmql entry from 0.3.0 to 0.4.0. No part of task 0064 asks for it, and the task report does not mention it. The bump is correct (main's lock has been stale since 6606e35 set packages/fmql/pyproject.toml to 0.4.0), but it lands unexplained in a docs-only task. Why it matters: From the report, a reviewer or the landing commit cannot tell why a lock file changed, which makes an unrelated change harder to review. What to do: Say in the task report that uv.lock's fmql entry is synced to the 0.4.0 in packages/fmql/pyproject.toml, and why; or take the lock change out of this task's diff and land it separately."
    state: open
description: The tag-rule bullet still cites step 5, which is now the merge step, so agents reading the map to learn the release flow land on the wrong step. The tag is created in step 6.
---

# Point the architecture map's tag rule at release step 6

## Goal

Pay off the tech debt the review of 0064-move-the-fmql-first-release-check-into-the-ordered left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0064.md`; the reviewer answered yes to: introduced.
- ac-2: review-2 of `reviews/0064.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.
