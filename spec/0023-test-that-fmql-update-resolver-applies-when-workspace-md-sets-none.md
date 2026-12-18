---
$schema: wanda-ide/spec/1
id: '0023'
title: 'Test that fmql update --resolver applies when WORKSPACE.md sets no resolver'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: workspace
ac:
  - id: ac-1
    text: 'With no resolver set in WORKSPACE.md, a CLI test finds that `fmql update --resolver uuid --dry-run` follows links written as uuids and shows changes to the documents they name.'
    state: done
  - id: ac-2
    text: 'A CLI test runs `fmql update --dry-run` without `--resolver` over links written as uuids, and it shows no change.'
    state: done
  - id: ac-3
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000626Z-batch-workspace-0002
---

# Test that fmql update --resolver applies when WORKSPACE.md sets no resolver

## Goal

`fmql update --resolver` sets the workspace's default resolver in place of `path`, and no test checks that it takes effect. Pin it.

## Report

- ac-1: Added `test_update_resolver_applies_when_workspace_sets_none` in `packages/fmql/tests/cli/test_update_cmd.py`. WORKSPACE.md sets no resolver and `b.md` has `parent: aaa`, a uuid. `fmql update 'MATCH (b)-[:parent]->(a) SET a.seen = true' --resolver uuid --dry-run` shows the diff for `a.md` and "1 changed". The test passes.
- ac-2: Added `test_update_without_resolver_does_not_follow_uuid_links`. The same command without `--resolver` shows no change ("0 changed"). The test passes.
- ac-3: Only `packages/fmql/tests/cli/test_update_cmd.py` changed, apart from this task's spec.
