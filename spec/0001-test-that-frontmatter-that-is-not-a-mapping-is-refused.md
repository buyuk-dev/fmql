---
$schema: wanda-ide/spec/1
id: '0001'
title: 'Test that frontmatter that is not a mapping is refused'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'A test parses a file whose frontmatter is a YAML list and gets an error saying the frontmatter must be a mapping, with both the normal and the fast parser.'
    state: open
  - id: ac-2
    text: 'A test does the same for frontmatter that is a plain string, and for such a file read from disk.'
    state: open
  - id: ac-3
    text: 'A test scans a workspace holding such a file and a valid one, and finds that the scan warns about the first, skips it and keeps the second.'
    state: open
  - id: ac-4
    text: 'A test runs `fmql serialize` on such a file and finds that it exits with code 2 and prints the error.'
    state: open
  - id: ac-5
    text: 'Only test files change.'
    state: open
---

# Test that frontmatter that is not a mapping is refused

## Goal

Frontmatter that is valid YAML but not a mapping is an error, and a workspace scan skips the file. No test checks it. Pin it as it behaves today.

## Notes

The error names the YAML type it got, and the two parsers name a list differently. Pin what each gives; do not make them agree.
