---
$schema: wanda-ide/spec/2
id: 70
title: 'Publish with a PyPI upload action that accepts metadata version 2.5'
status: done
priority: 1
created: 2026-12-18
updated: 2026-12-18
depends_on: []
tags: [release, ci]
ac:
  - id: ac-1
    text: 'Both publish workflows upload with `pypa/gh-action-pypi-publish` v1.14.3, pinned by its commit `7245906fb61fa33a13554f9d5fb856fe61758086`, as the workflows pin their other actions.'
    state: done
  - id: ac-2
    text: '`make release-check` runs `twine check` from twine 7.0.0, the version that action uses, on the sdist and wheel it builds, and fails when that check fails.'
    state: done
  - id: ac-3
    text: 'The release-check tests find that a failed `twine check` fails the release check.'
    state: done
  - id: ac-4
    text: '`docs/monorepo.md` names the `twine check` among what `make release-check` checks, and says its twine version follows the publish action''s.'
    state: done
runs:
  - 20261218T213417Z-0070-publish-with-a-pypi-upload-action-that-accepts-metadata
---

# Publish with a PyPI upload action that accepts metadata version 2.5

## Goal

The publish run for `core-v0.4.0` built fmql and passed its tests, then failed at the upload: `InvalidDistribution: Invalid distribution metadata: '2.5' is not a valid metadata version`. The build installs the newest hatchling, which writes `Metadata-Version: 2.5`, and the pinned upload action, v1.14.0, runs a twine that does not accept it. Nothing reached PyPI. v1.14.3 runs twine 7.0.0, which does. Make `make release-check` run the same check, so this shows before a tag is pushed.

## Decisions

- [x] `make release-check` runs the upload action's `twine check`, so a package the upload would refuse fails the check.

## Report

- ac-1: `.github/workflows/publish-core.yml` and `publish-semantic.yml` now use `pypa/gh-action-pypi-publish@7245906fb61fa33a13554f9d5fb856fe61758086 # v1.14.3`, the same commit-pin form as the other actions (checked with grep).
- ac-2: `scripts/release_check.py` gains `check_metadata`, run after each build: `uvx --from twine==7.0.0 twine check --strict` on the sdist and wheel, failing the check as `twine check of <package> failed`. Ran the same command by hand on real builds of fmql 0.4.0 and fmql-semantic 0.1.3: all four PASSED. ADR 0041 records the choice.
- ac-3: `scripts/tests/test_release_check.py`: a `twine check of fmql-semantic` case in `test_check_stops_at_the_first_failure_and_says_what_failed`, and `test_twine_of_the_upload_action_checks_the_sdist_and_wheel_of_each_build`. They fail on the old script and pass on the new (run by name).
- ac-4: `docs/monorepo.md` step 4 names `twine check --strict` and says its version follows the upload action's (twine 7.0.0 for v1.14.3); the Makefile help line is updated.
