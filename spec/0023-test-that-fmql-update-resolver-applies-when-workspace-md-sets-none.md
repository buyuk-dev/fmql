---
$schema: wanda-ide/spec/1
id: '0023'
title: 'Test that fmql update --resolver applies when WORKSPACE.md sets no resolver'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: workspace
ac:
  - id: ac-1
    text: 'With no resolver set in WORKSPACE.md, a CLI test finds that `fmql update --resolver uuid --dry-run` follows links written as uuids and shows changes to the documents they name.'
    state: open
  - id: ac-2
    text: 'A CLI test runs `fmql update --dry-run` without `--resolver` over links written as uuids, and it shows no change.'
    state: open
  - id: ac-3
    text: 'Only test files change.'
    state: open
---

# Test that fmql update --resolver applies when WORKSPACE.md sets no resolver

## Goal

`fmql update --resolver` sets the workspace's default resolver in place of `path`, and no test checks that it takes effect. Pin it.
