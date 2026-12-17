---
$schema: wanda-ide/spec/1
id: '0041'
title: 'Publish a tag only when its commit is on main and passes the lint and tests'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, release, ci]
ac:
  - id: ac-1
    text: 'Each publish workflow stops before building when the tagged commit fails the lint or tests that CI runs for its package.'
    state: open
  - id: ac-2
    text: 'Each publish workflow stops before building when the tagged commit is not on `main`.'
    state: open
  - id: ac-3
    text: 'Every doc that describes what the publish workflows check names the lint, the tests and the check for `main`.'
    state: open
---

# Publish a tag only when its commit is on main and passes the lint and tests

## Goal

Today a pushed tag publishes its commit to PyPI with no lint, no tests and no check that the commit is on `main`. Make the publish workflows check the commit before they build it.

## Notes

These checks first run for real at the next tag push, which publishes to PyPI. By default, `actions/checkout` fetches only the tagged commit, which is not enough to tell whether `main` holds it.

## Decisions

- [ ] A tag publishes only when its commit is on `main` and passes the lint and tests, because today a tag on any commit publishes untested code.
