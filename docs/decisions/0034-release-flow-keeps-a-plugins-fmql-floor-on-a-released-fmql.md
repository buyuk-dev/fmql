---
id: 0034
title: The release flow, not the release check, keeps a plugin's fmql floor on a released fmql
status: accepted
date: 2026-12-18
context_task: 0056
---

## Context

`make release-check PKG=fmql-semantic` installs the plugin together with an `fmql` wheel built from the same clone (ADR 0028). So it passes when the plugin relies on `fmql` changes that are not on PyPI yet, while a user's `pip install fmql-semantic` takes the older `fmql` from PyPI and breaks. PyPI never takes the same version twice, so such a broken release stays.

Two ways to close the gap:

- Document it: the release flow says that such a plugin release needs an `fmql` release first, and that the plugin's `fmql>=` requirement is raised to that version.
- Check it: the release check fails when no `core-v*` tag satisfies the plugin's `fmql` requirement.

## Decision

The release flow in `docs/monorepo.md` documents it; the release check does not check it.

A check on tags would not catch the case it is for. A plugin that relies on unreleased `fmql` changes while still declaring an older, released floor (`fmql>=0.3.0` today) passes it, because a `core-v*` tag satisfies that floor. Only the step a person or agent takes, raising the floor to the `fmql` release that has the changes, makes the requirement say what the plugin needs; once it is raised, `pip` itself refuses to install the plugin until that `fmql` is on PyPI. ADR 0029 already asks for that step, so the release flow now names it where a release is prepared.

## Consequences

- Nothing in `make release-check` catches a forgotten `fmql` release or floor raise: the person or agent preparing a plugin release has to follow the documented step.
- The release check stays unchanged, with no tag parsing or version-specifier matching to keep up.
- If installing the plugin against the PyPI `fmql` its floor names is ever wanted, that is a separate check, which needs the network and a second install.
