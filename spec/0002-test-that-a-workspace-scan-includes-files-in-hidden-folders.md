---
$schema: wanda-ide/spec/1
id: '0002'
title: 'Test that a workspace scan includes files in hidden folders'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: workspace
ac:
  - id: ac-1
    text: 'A test builds a workspace with a file inside a hidden folder, such as `.x/y.md`, and finds that file among its documents.'
    state: done
  - id: ac-2
    text: 'A query over all documents of that workspace lists the file in the hidden folder.'
    state: done
  - id: ac-3
    text: 'The test fails if the scan skips hidden folders.'
    state: done
  - id: ac-4
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000626Z-batch-workspace-0002
---

# Test that a workspace scan includes files in hidden folders

## Goal

A workspace scan reads files in hidden folders today, and no test checks it. Pin it, so a later change cannot drop them unnoticed.

## Report

- ac-1: Added `test_scan_includes_files_in_hidden_folders` in `packages/fmql/tests/test_workspace.py`: a workspace with `a.md` and `.x/y.md` has both among `ws.packets`. The test passes.
- ac-2: The same test checks that `Query(ws).all().ids()` lists `.x/y.md`.
- ac-3: I temporarily made `Workspace._scan` skip paths with a dot-prefixed part. The test failed, and I restored `workspace.py`.
- ac-4: Only `packages/fmql/tests/test_workspace.py` changed, apart from this task's spec.
