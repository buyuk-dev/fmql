---
$schema: wanda-ide/spec/2
id: 59
title: Make the architecture maps and a test agree on the fmql 0.3.0 floor
status: done
priority: 2
tags:
  - tech-debt
from: 0039-raise-fmql-semantics-lowest-fmql-version-to-the-one-its-tests-run-on
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Architecture maps still declare fmql >=0.2 (.wanda/architecture/stack.md:56). What is wrong: The tracked architecture maps still give the floor as fmql >=0.2 (stack.md:56; infrastructure.md:32 and :58; architecture.md:377) and say the suite 'runs only against the workspace copy (0.3.0)' (tests.md:237). This change updated docs/fmql-semantic.md but not these maps. Why it matters: The maps are the project's reference for this dependency and the onboarding reads them. After this change they disagree with the declared floor on the one fact the task changed. What to do: Update each fmql >=0.2 mention to the floor finally declared (which may change once the first two findings are fixed), and correct the tests.md:237 statement to describe what the suite actually runs against."
    state: done
  - id: ac-2
    text: "No automated check holds the 0.3.0 floor (packages/fmql-semantic/tests/ (no test covers the floor); docs/decisions/0029-fmql-semantic-declares-the-fmql-version-its-tests-run-on.md). What is wrong: The plugin was shown to work on the released fmql 0.3.0 only by a one-off manual run with the core-v0.3.0 source on PYTHONPATH. No test or make target repeats that run. The default suite runs on the workspace fmql, which is 0.3.0 plus unreleased commits, and `make release-check` installs this clone's fmql wheel, so neither covers the floor. Why it matters: The task's goal is a declaration the tests back. Without a check, the next import of a name added after 0.3.0 (as ConfigError was) keeps `fmql>=0.3.0` false while every test passes. The first review had to find that failure by hand. What to do: Add an automated check that fails if the plugin needs something absent from fmql 0.3.0. For example, a test or script that runs the plugin's suite, or at least its import, against the core-v0.3.0 source. If a full run is too costly, a test that checks the plugin's `fmql` imports against a list of names in 0.3.0 is enough. It should fail on the old `from fmql.errors import ConfigError` and pass on the current code."
    state: done
description: The maps still give fmql >=0.2 as the floor, and no test catches a plugin import of a name newer than fmql 0.3.0, so the floor can go false unnoticed.
batch: debt-docs
runs:
  - 20261218T193314Z-batch-debt-docs-0058
---

# Make the architecture maps and a test agree on the fmql 0.3.0 floor

## Goal

Pay off the tech debt the review of 0039-raise-fmql-semantics-lowest-fmql-version-to-the-one-its-tests-run-on left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-4 of `reviews/0039.md`; the reviewer answered yes to: introduced.
- ac-2: review-5 of `reviews/0039.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Changed `fmql>=0.2` to `fmql>=0.3.0` in stack.md, infrastructure.md (two places), architecture.md (two places); tests.md now says the suite runs on the workspace copy (0.3.0 plus later commits) and that `test_fmql_names.py` checks names against 0.3.0. `grep 'fmql>=0.2'` in `.wanda/architecture` finds nothing.
- ac-2: Added `test_every_name_the_plugin_imports_from_fmql_exists_in_fmql_0_3_0` to packages/fmql-semantic/tests/test_fmql_names.py, with a list of the names `core-v0.3.0` defines (read from the git tag). Passes on current code; with `from fmql.errors import ConfigError` added to a plugin module it failed naming `fmql.errors.ConfigError`, and I reverted that.
