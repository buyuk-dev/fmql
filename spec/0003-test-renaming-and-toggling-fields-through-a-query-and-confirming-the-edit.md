---
$schema: wanda-ide/spec/1
id: '0003'
title: 'Test renaming and toggling fields through a query, and confirming the edit'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A test renames a field through a query and finds the key renamed in each matching file, with its value kept.'
    state: open
  - id: ac-2
    text: 'A test toggles a true-or-false field through a query and finds it flipped in each matching file.'
    state: open
  - id: ac-3
    text: 'Renaming a field that a file does not have leaves that file unchanged.'
    state: open
  - id: ac-4
    text: 'Renaming a field onto a key that the file already has is an error for that file, and the file stays unchanged.'
    state: open
  - id: ac-5
    text: 'Toggling a field that is missing, or is not true or false, is an error for that file, and the file stays unchanged.'
    state: open
  - id: ac-6
    text: 'Applying a plan that must be confirmed, with no confirm function given, asks once through the CLI prompt.'
    state: open
  - id: ac-7
    text: 'A yes writes the files, and a no leaves them unchanged and reports the apply as aborted.'
    state: open
  - id: ac-8
    text: 'Applying with a preview output writes the preview there before it asks.'
    state: open
  - id: ac-9
    text: 'A plan with no changes shows no preview and does not ask.'
    state: open
  - id: ac-10
    text: 'No test opens the terminal.'
    state: open
  - id: ac-11
    text: 'Only test files change.'
    state: open
---

# Test renaming and toggling fields through a query, and confirming the edit

## Goal

Renaming and toggling a field are tested one layer down, never through a query, and confirming an edit is tested only with a confirm function passed in. Pin both as they behave today.

## Notes

The real prompt reads the terminal, so a test that reaches it waits for input. Replace it in every test.
