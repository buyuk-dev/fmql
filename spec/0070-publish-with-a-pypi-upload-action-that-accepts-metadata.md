---
$schema: wanda-ide/spec/2
id: 70
title: 'Publish with a PyPI upload action that accepts metadata version 2.5'
status: todo
priority: 1
created: 2026-12-18
updated: 2026-12-18
depends_on: []
tags: [release, ci]
ac:
  - id: ac-1
    text: 'Both publish workflows upload with `pypa/gh-action-pypi-publish` v1.14.3, pinned by its commit `7245906fb61fa33a13554f9d5fb856fe61758086`, as the workflows pin their other actions.'
    state: open
  - id: ac-2
    text: '`make release-check` runs `twine check` from twine 7.0.0, the version that action uses, on the sdist and wheel it builds, and fails when that check fails.'
    state: open
  - id: ac-3
    text: 'The release-check tests find that a failed `twine check` fails the release check.'
    state: open
  - id: ac-4
    text: '`docs/monorepo.md` names the `twine check` among what `make release-check` checks, and says its twine version follows the publish action''s.'
    state: open
---

# Publish with a PyPI upload action that accepts metadata version 2.5

## Goal

The publish run for `core-v0.4.0` built fmql and passed its tests, then failed at the upload: `InvalidDistribution: Invalid distribution metadata: '2.5' is not a valid metadata version`. The build installs the newest hatchling, which writes `Metadata-Version: 2.5`, and the pinned upload action, v1.14.0, runs a twine that does not accept it. Nothing reached PyPI. v1.14.3 runs twine 7.0.0, which does. Make `make release-check` run the same check, so this shows before a tag is pushed.

## Decisions

- [x] `make release-check` runs the upload action's `twine check`, so a package the upload would refuse fails the check.
