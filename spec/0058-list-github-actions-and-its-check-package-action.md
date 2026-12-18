---
$schema: wanda-ide/spec/2
id: 58
title: List .github/actions and its check-package action in WORKSPACE.md
status: todo
priority: 3
tags:
  - tech-debt
from: 0041-publish-a-tag-only-when-its-commit-is-on-main-and-passes-the-lint-and-tests
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "WORKSPACE.md does not list .github/actions (WORKSPACE.md:29). What is wrong: The workspace structure lists only .github/workflows/ (CI and the publish workflows), not the new .github/actions/check-package composite action that all three workflows use. Why it matters: WORKSPACE.md is the map agents read to find things. The lint and test commands for CI and publishing now live in a folder the map does not mention. What to do: WORKSPACE.md's structure lists .github/actions/ and says it holds the check-package action, used by ci.yml and the publish workflows."
    state: open
description: WORKSPACE.md is the map agents read to find things, but it lists only .github/workflows. The lint and test commands for CI and publishing now sit in an action the map does not mention.
batch: debt-docs
---

# List .github/actions and its check-package action in WORKSPACE.md

## Goal

Pay off the tech debt the review of 0041-publish-a-tag-only-when-its-commit-is-on-main-and-passes-the-lint-and-tests left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0041.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.
