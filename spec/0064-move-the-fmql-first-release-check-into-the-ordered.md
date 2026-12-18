---
$schema: wanda-ide/spec/2
id: 64
title: Move the fmql-first release check into the ordered release steps
status: done
priority: 3
tags:
  - tech-debt
from:
  - 0054-live-search-tests-show-the-index-cli-output-when
  - 0056-close-the-gaps-in-release-checks-failure-handling
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "fmql-first rule sits after the release steps (docs/monorepo.md:63). What is wrong: The paragraph saying a plugin release that relies on unreleased fmql needs an fmql release and a raised `fmql>=` floor first comes after step 7 of the ordered list. The next paragraph tells an agent to prepare a release by doing steps 1 to 3. ADR 0034 says the flow names this step 'where a release is prepared', but it doesn't. Why it matters: ADR 0034 makes this documented step the only safeguard: release-check passes either way, and PyPI never takes a version twice. A person or agent following the numbered steps 1 to 3 can bump, add the CHANGELOG entry and pass the check without reaching the rule. What to do: The release flow puts the check (does the plugin rely on fmql changes not on PyPI? then release fmql first and raise the floor) inside the ordered steps before 'Bump the version', for example as a first step or part of step 1, so steps 1 to 3 cover it."
    state: done
description: The check for plugin releases that need unreleased fmql sits after the numbered steps, so steps 1 to 3 skip it. release-check passes either way, and PyPI never takes a version twice.
runs:
  - 20261218T205054Z-0064-move-the-fmql-first-release-check-into-the-ordered
  - 20261218T205750Z-0064-move-the-fmql-first-release-check-into-the-ordered
---

# Move the fmql-first release check into the ordered release steps

## Goal

Pay off the tech debt the review of batch-debt-tooling-0054 (0054-live-search-tests-show-the-index-cli-output-when, 0056-close-the-gaps-in-release-checks-failure-handling) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/batch-debt-tooling-0054.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Moved the fmql-floor rule out of the paragraph after the ordered list (`docs/monorepo.md`) into a new step 1, "Check the plugin's `fmql` floor", before "Bump the version". It keeps the same rule: release `fmql` first with the same steps, raise the plugin's `fmql>=` floor, then release the plugin. The paragraph is gone from after the list. Steps renumber to 1-8, so the agent's prep is now "steps 1 to 4" (the check is covered) and the person's is "steps 5 to 8". The `release-check` pointer to the tag step now says "step 6". ADR 0034's "where a release is prepared" now holds, so no ADR was added. Checked by reading `docs/monorepo.md` lines 45-66: step 1 precedes "Bump the version", no fmql-floor paragraph follows the list, and no `steps N` or `step N` reference is left stale. `make format` ran clean (black, no code changes); no test covers the docs and none was run.
