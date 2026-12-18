---
id: 0041
title: make release-check runs the twine check of the upload action
status: accepted
date: 2026-12-18
context_task: 0070
---

## Context

The `core-v0.4.0` publish built fmql and passed its tests, then failed at the upload: `InvalidDistribution: Invalid distribution metadata: '2.5' is not a valid metadata version`. The build installs the newest hatchling, which writes `Metadata-Version: 2.5`, and the pinned upload action, `pypa/gh-action-pypi-publish` v1.14.0, ran a twine that does not accept it. `make release-check` built the package and installed it, but nothing in it read the metadata the way the upload does, so the failure showed only after the tag was pushed.

## Decision

- **The publish workflows upload with `pypa/gh-action-pypi-publish` v1.14.3**, pinned by its commit like their other actions. It runs twine 7.0.0, which accepts metadata 2.5.
- **`make release-check` runs `twine check --strict` on each sdist and wheel it builds**, with `uvx --from twine==7.0.0`, right after the wheel's contents check. `--strict` is how the action checks what it uploads, so a package the upload would refuse fails here.
  - The version is `TWINE_VERSION` in `scripts/release_check.py`. It follows the action: whoever raises the action's pin raises it too (`docs/monorepo.md` says so).
  - Not twine from the repo's own dependencies: its version would drift from the action's, and the check would pass what the upload refuses, or the reverse.
  - Not the action's own check, which runs only in the publish run, after the tag is pushed.

## Consequences

- A metadata problem of the kind that stopped `core-v0.4.0` fails `make release-check`, before a tag is pushed.
- `make release-check` needs `uvx` to fetch twine 7.0.0 from PyPI, as it already needs PyPI for the install step.
- Two places carry the twine version, the action's pin and `TWINE_VERSION`; nothing but the docs keeps them equal.
