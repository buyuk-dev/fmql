---
$schema: wanda-ide/spec/1
id: '0018'
title: 'Add property tests for round trips, the two YAML readers and edits'
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'Hypothesis is in the root `dev` dependency group.'
    state: open
  - id: ac-2
    text: 'A settings profile makes every test run try the same inputs, with no deadline and a set limit on examples.'
    state: open
  - id: ac-3
    text: 'The property tests make the core test suite no more than 10 seconds slower.'
    state: open
  - id: ac-4
    text: 'A property test builds documents from generated parts, and finds that parsing one and writing it back gives the same bytes.'
    state: open
  - id: ac-5
    text: 'The parts cover a byte order mark or none, LF or CRLF line endings, no frontmatter or an empty one or a mapping, and a body that holds lines of three dashes and may end without a newline.'
    state: open
  - id: ac-6
    text: 'Each counterexample found is kept on the test as an explicit example.'
    state: open
  - id: ac-7
    text: 'A property test generates YAML mappings of text, numbers, true-or-false values, nulls, dates, times and nested lists and mappings, and finds that both readers read the same values.'
    state: open
  - id: ac-8
    text: 'The generated text includes strings that look like numbers, dates, booleans and null.'
    state: open
  - id: ac-9
    text: 'The test is skipped when PyYAML has no libyaml, as the existing libyaml tests are.'
    state: open
  - id: ac-10
    text: 'A property test turns a generated document into the `{header, body}` shape and back, as JSON and as YAML, and finds its body unchanged byte for byte.'
    state: open
  - id: ac-11
    text: 'Its header values come back equal, for the value types JSON can carry.'
    state: open
  - id: ac-12
    text: '`header` is left out exactly when the document had no frontmatter.'
    state: open
  - id: ac-13
    text: 'A property test sets one new key on a generated document, and finds the body unchanged byte for byte and every other key with its value.'
    state: open
  - id: ac-14
    text: 'With fast writes, an edit that sets every key to the value it has leaves the file unchanged.'
    state: open
---

# Add property tests for round trips, the two YAML readers and edits

## Goal

The project has no property-based tests, and the contracts that fmql's edits rest on hold for every input. Add Hypothesis, with repeatable runs, and check those contracts on generated documents.

## Notes

A counterexample that shows a bug is fixed in this task, unless the fix changes documented behaviour; then the example is marked as an expected failure, and the report names the bug.

A plain value shaped like a date or number that is not a valid one is read as text with a warning. JSON turns dates into text, so the header-and-body test uses only the value types JSON can carry. Hypothesis refuses per-test fixtures such as `tmp_path`, so a test that writes files makes its own temporary folder.
