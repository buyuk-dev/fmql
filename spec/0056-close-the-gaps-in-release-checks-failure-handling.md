---
$schema: wanda-ide/spec/2
id: 56
title: 'Close the gaps in release-check''s failure handling, tests and docs'
status: todo
priority: 3
tags:
  - tech-debt
from: 0020-add-make-release-check-which-builds-and-tries-a-package-and-document-the-release-steps
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "WORKSPACE.md does not list scripts/ (WORKSPACE.md:28). What is wrong: The change adds a top-level `scripts/` folder (release_check.py and its tests in scripts/tests/), but WORKSPACE.md's workspace structure still lists only packages/, docs/, examples/, .github/workflows/, spec/, .wanda/ and the local leftovers. Why it matters: WORKSPACE.md is the map agents and people read to find their way around the workspace; a folder missing from it is hard to discover, and nothing there says the release check lives there. What to do: WORKSPACE.md's structure lists `scripts/`: repository tooling, `release_check.py` behind `make release-check`, with its tests in `scripts/tests/`."
    state: open
  - id: ac-2
    text: "README Development section omits make release-check (packages/fmql/README.md:776). What is wrong: The Development section (also the root README, a symlink to it) lists the Makefile targets, but not the new `make release-check PKG=<package>`, and it does not point to the release flow in docs/monorepo.md. Why it matters: A contributor reading the README's list of make targets does not learn that a release check exists or where the release steps are written down. What to do: The README's Development section lists `make release-check PKG=<package>` with a one-line description and a pointer to the release flow in docs/monorepo.md."
    state: open
  - id: ac-3
    text: "Backend import failure reported as a missing backend (scripts/release_check.py:119). What is wrong: fmql's discover_backends skips a backend whose entry point fails to import and only prints a warning to stderr. So the likeliest load failure, such as a dependency missing from the wheel's requirements, ends as 'the installed fmql-semantic has no 'semantic' backend', even though check_wheel has just found that entry point. The test's `loaded=False` 'ImportError: boom' listing is a shape fmql never produces for an import error. Why it matters: The final message names the wrong failure, so whoever runs the check is pointed at registration and not at the import error. The realistic import-failure path also has no test. What to do: When the backend is missing from the listing, check_backend's message says that the backend did not load or is not registered, and points to fmql's warning printed above. A test covers a listing without the backend, the way fmql reports an import failure."
    state: open
  - id: ac-4
    text: "Release flow ignores a plugin needing unreleased fmql (docs/monorepo.md:45). What is wrong: The check installs fmql-semantic together with this clone's fmql wheel, so it passes when the plugin relies on fmql changes that are not on PyPI yet (fmql-semantic declares only `fmql>=0.2`). Neither the check nor the documented steps say that, in that case, fmql must be released first and the plugin's fmql requirement raised. Why it matters: A person can tag and publish a plugin release that the check passed but that breaks for users, whose pip install takes the older fmql from PyPI. PyPI never takes the same version twice, so the broken release stays. What to do: docs/monorepo.md's release flow says that a plugin release relying on unreleased fmql changes first needs an fmql release, and that the plugin's `fmql>=` requirement must be raised to that version. Alternatively, the release check fails when the plugin's fmql requirement is satisfied by no version with a `core-v*` tag."
    state: open
  - id: ac-5
    text: "Tag test depends on the user's git config (scripts/tests/test_release_check.py:78). What is wrong: The test's `git` helper runs `git commit` and `git tag` with the user's global git config and ignores their exit codes (no `check=True`). Why it matters: With commit.gpgsign or tag.gpgSign set globally, git signs or opens an editor, so the test can hang or fail. A failed setup step then shows up as a confusing 'DID NOT RAISE', not as the git error. What to do: The helper runs git with `check=True`, with signing turned off (`-c commit.gpgsign=false -c tag.gpgSign=false`) and isolated from the global config (for example GIT_CONFIG_GLOBAL=/dev/null), so the test passes or fails the same way on any machine."
    state: open
  - id: ac-6
    text: "Missing CHANGELOG ends in a traceback (scripts/release_check.py:68). What is wrong: check_changelog reads the file without handling its absence, so a package without CHANGELOG.md (such as a new plugin, which ADR 0028 says needs only a new Package entry) raises FileNotFoundError, and main prints a traceback, not 'Release check failed: …'. Output from `fmql list-backends` that is not valid JSON likewise escapes as a JSONDecodeError traceback. Why it matters: Every other failure ends in one 'Release check failed: <what>' line with exit code 1. These cases break that contract and hide the failed step in a stack trace. What to do: A missing CHANGELOG.md, and a listing that does not parse, each raise CheckFailed with a message naming the step, and a test covers the missing CHANGELOG."
    state: open
description: The check passes a plugin that needs unreleased fmql, so a release can ship broken and stay broken on PyPI. Its error messages, tag test and docs miss cases too.
batch: debt-tooling
---

# Close the gaps in release-check's failure handling, tests and docs

## Goal

Pay off the tech debt the review of 0020-add-make-release-check-which-builds-and-tries-a-package-and-document-the-release-steps left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0020.md`; the reviewer answered yes to: introduced.
- ac-2: review-2 of `reviews/0020.md`; the reviewer answered yes to: introduced.
- ac-3: review-3 of `reviews/0020.md`; the reviewer answered yes to: introduced, own-code.
- ac-4: review-4 of `reviews/0020.md`; the reviewer answered yes to: introduced, own-code.
- ac-5: review-5 of `reviews/0020.md`; the reviewer answered yes to: introduced, own-code.
- ac-6: review-6 of `reviews/0020.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.
