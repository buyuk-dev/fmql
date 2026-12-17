---
$schema: wanda-ide/spec/1
id: '0020'
title: 'Add make release-check, which builds and tries a package, and document the release steps'
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: ['0015']
tags: [onboarding, release]
ac:
  - id: ac-1
    text: '`make release-check PKG=<package>` checks one package, `fmql` or `fmql-semantic`.'
    state: open
  - id: ac-2
    text: 'The release check fails when the package''s CHANGELOG has no entry for its current version.'
    state: open
  - id: ac-3
    text: 'The release check fails when the clone already has the tag that would release the package''s current version.'
    state: open
  - id: ac-4
    text: 'The release check runs the project''s lint and tests, and fails when either fails.'
    state: open
  - id: ac-5
    text: 'The release check stops at its first failure and says what failed.'
    state: open
  - id: ac-6
    text: 'When every check passes, the release check prints the commands a person runs to tag and push the release.'
    state: open
  - id: ac-7
    text: 'The release check creates no tag and pushes or uploads nothing.'
    state: open
  - id: ac-8
    text: '`make help` lists `release-check`.'
    state: open
  - id: ac-9
    text: '`make release-check` builds the package''s sdist and wheel in a folder outside the repository.'
    state: open
  - id: ac-10
    text: 'The release check installs that wheel into a fresh virtual environment.'
    state: open
  - id: ac-11
    text: 'For `fmql-semantic`, the release check installs `fmql` from a wheel built in the same clone, not from PyPI.'
    state: open
  - id: ac-12
    text: 'The release check fails unless the installed package reports the version being released.'
    state: open
  - id: ac-13
    text: 'The release check fails unless the installed package''s search backend loads.'
    state: open
  - id: ac-14
    text: 'The release check fails unless the wheel holds the package and the entry point that registers its search backend.'
    state: open
  - id: ac-15
    text: 'A failed build or install fails the release check and says which one failed.'
    state: open
  - id: ac-16
    text: 'The release flow in docs/monorepo.md lists every release step in order, from the version bump to checking the package''s page on PyPI.'
    state: open
  - id: ac-17
    text: 'docs/monorepo.md says that an agent may prepare a release on a branch, up to a passing `make release-check`.'
    state: open
  - id: ac-18
    text: 'docs/monorepo.md says that a person does every release step from the merge to `main` onward.'
    state: open
---

# Add make release-check, which builds and tries a package, and document the release steps

## Goal

Make the checking part of a PyPI release one command an agent can run, which builds the package and tries it the way a user installs it. Write down every release step and who does it, so that a person's part shrinks to deciding, tagging and watching the publish run.

## Notes

The repository root holds old, ignored build leftovers, which a build there would mix in. Installed alone, `fmql-semantic` pulls `fmql` from PyPI, and the check would then miss the pair being released. For `fmql-semantic`, `fmql version` prints the core's version; the semantic backend reports its own version in `fmql list-backends --format json`.

The steps, in order: bump the version, add the CHANGELOG entry, run `make release-check`, merge to `main`, create and push the tag, watch the publish run, then check the package's page on PyPI.
