---
$schema: wanda-ide/spec/2
id: 69
title: Document the plain-help fixture and CI variables in the architecture maps
status: todo
priority: 3
tags:
  - tech-debt
from: 0066-keep-help-text-plain-in-tests-and-make-release-check-run
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Architecture maps miss the plain-help fixture and release-check's CI variables (.wanda/architecture/infrastructure.md:194). What is wrong: The maps' list of how CI differs from local `make` runs (infrastructure.md:194-198) and their list of what the test conftests do (stack.md:155-157, architecture.md:555-563) say nothing of the new `_plain_help` autouse fixture in both packages' conftests. Nor do they mention that `make release-check` now runs `make test` with `CI=true GITHUB_ACTIONS=true`, or that Typer styles help when CI sets `GITHUB_ACTIONS`. Why it matters: These maps are where a reader looks to learn why a test behaves differently on CI. They don't record the one CI-only difference that broke the 0.4.0 publish, or the mechanism that now neutralises it. What to do: infrastructure.md's 'How CI differs from the local make targets' says that CI sets `CI` and `GITHUB_ACTIONS`, that the conftests' `_plain_help` fixture keeps Typer's help plain anyway, and that `make release-check` runs the tests with both variables set (ADR 0037). stack.md's and architecture.md's conftest lists include the `_plain_help` fixture."
    state: open
description: The maps omit the CI-only difference that broke the 0.4.0 publish and the fixture that now neutralises it. A reader looking for why a test differs on CI finds nothing.
---

# Document the plain-help fixture and CI variables in the architecture maps

## Goal

Pay off the tech debt the review of 0066-keep-help-text-plain-in-tests-and-make-release-check-run left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0066.md`; the reviewer answered yes to: introduced.
- Filed by the harness, when the task landed.
