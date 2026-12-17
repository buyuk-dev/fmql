---
$schema: wanda-ide/spec/1
id: '0039'
title: 'Raise fmql-semantic''s lowest fmql version to the one its tests run on'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, semantic, packaging]
ac:
  - id: ac-1
    text: 'fmql-semantic requires fmql 0.3.0 or later.'
    state: open
  - id: ac-2
    text: 'The plugin''s CHANGELOG says so.'
    state: open
---

# Raise fmql-semantic's lowest fmql version to the one its tests run on

## Goal

fmql-semantic says it works with fmql 0.2 and later, but its tests only ever run against fmql 0.3.0. Make the declaration true.

## Decisions

- [ ] The lowest version is raised to what the tests run on, rather than tested in a CI job that installs fmql 0.2.
