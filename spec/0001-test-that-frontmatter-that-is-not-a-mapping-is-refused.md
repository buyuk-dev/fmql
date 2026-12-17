---
$schema: wanda-ide/spec/1
id: '0001'
title: 'Test that frontmatter that is not a mapping is refused'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'A test parses a file whose frontmatter is a YAML list and gets an error saying the frontmatter must be a mapping, with both the normal and the fast parser.'
    state: done
  - id: ac-2
    text: 'A test does the same for frontmatter that is a plain string, and for such a file read from disk.'
    state: done
  - id: ac-3
    text: 'A test scans a workspace holding such a file and a valid one, and finds that the scan warns about the first, skips it and keeps the second.'
    state: done
  - id: ac-4
    text: 'A test runs `fmql serialize` on such a file and finds that it exits with code 2 and prints the error.'
    state: done
  - id: ac-5
    text: 'Only test files change.'
    state: done
runs:
  - 20261217T234838Z-0001-test-that-frontmatter-that-is-not-a-mapping-is-refused
---

# Test that frontmatter that is not a mapping is refused

## Goal

Frontmatter that is valid YAML but not a mapping is an error, and a workspace scan skips the file. No test checks it. Pin it as it behaves today.

## Notes

The error names the YAML type it got, and the two parsers name a list differently. Pin what each gives; do not make them agree.

## Report

- ac-1: `test_frontmatter_that_is_not_a_mapping_raises` in `packages/fmql/tests/test_parser.py` parses list frontmatter with the normal parser and the fast parser. It pins the exact `ParseError` text: "frontmatter must be a YAML mapping, got CommentedSeq" (normal) and "... got list" (fast). Checked with `uv run pytest tests/test_parser.py::test_frontmatter_that_is_not_a_mapping_raises` (passes).
- ac-2: The same test covers plain-string frontmatter with both parsers ("... got str"). `test_parse_file_refuses_string_frontmatter` in `packages/fmql/tests/test_parser.py` does the same for a file read from disk with `parse_file`, with both parsers. Checked with pytest on both tests (pass).
- ac-3: `test_frontmatter_that_is_not_a_mapping_skipped_with_warning` in `packages/fmql/tests/test_workspace.py` scans a workspace holding `bad.md` (list frontmatter) and `good.md` (valid), with the normal and fast parsers. It checks for the warning "skipped bad.md: frontmatter must be a YAML mapping, got CommentedSeq|list", that `bad.md` is skipped, and that `good.md` is kept. Checked with pytest on that test (passes).
- ac-4: `test_serialize_frontmatter_that_is_not_a_mapping` in `packages/fmql/tests/cli/test_serialize_cmd.py` runs `fmql serialize` on a file with list frontmatter. It checks for exit code 2, empty stdout, and stderr "error: frontmatter must be a YAML mapping, got CommentedSeq". Checked with pytest on that test (passes).
- ac-5: `git status` shows changes only in the three test files above, plus this task file's criterion states and report. No source, docs or ADR changes: the task only pins current behaviour, so there was no design choice to record.
