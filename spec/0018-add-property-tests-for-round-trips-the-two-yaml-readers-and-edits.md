---
$schema: wanda-ide/spec/1
id: '0018'
title: 'Add property tests for round trips, the two YAML readers and edits'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'Hypothesis is in the root `dev` dependency group.'
    state: done
  - id: ac-2
    text: 'A settings profile makes every test run try the same inputs, with no deadline and a set limit on examples.'
    state: done
  - id: ac-3
    text: 'The property tests make the core test suite no more than 10 seconds slower.'
    state: done
  - id: ac-4
    text: 'A property test builds documents from generated parts, and finds that parsing one and writing it back gives the same bytes.'
    state: done
  - id: ac-5
    text: 'The parts cover a byte order mark or none, LF or CRLF line endings, no frontmatter or an empty one or a mapping, and a body that holds lines of three dashes and may end without a newline.'
    state: done
  - id: ac-6
    text: 'Each counterexample found is kept on the test as an explicit example.'
    state: done
  - id: ac-7
    text: 'A property test generates YAML mappings of text, numbers, true-or-false values, nulls, dates, times and nested lists and mappings, and finds that both readers read the same values.'
    state: done
  - id: ac-8
    text: 'The generated text includes strings that look like numbers, dates, booleans and null.'
    state: done
  - id: ac-9
    text: 'The test is skipped when PyYAML has no libyaml, as the existing libyaml tests are.'
    state: done
  - id: ac-10
    text: 'A property test turns a generated document into the `{header, body}` shape and back, as JSON and as YAML, and finds its body unchanged byte for byte.'
    state: done
  - id: ac-11
    text: 'Its header values come back equal, for the value types JSON can carry.'
    state: done
  - id: ac-12
    text: '`header` is left out exactly when the document had no frontmatter.'
    state: done
  - id: ac-13
    text: 'A property test sets one new key on a generated document, and finds the body unchanged byte for byte and every other key with its value.'
    state: done
  - id: ac-14
    text: 'With fast writes, an edit that sets every key to the value it has leaves the file unchanged.'
    state: done
runs:
  - 20261218T004005Z-0018-add-property-tests-for-round-trips-the-two-yaml-readers-and-edits
---

# Add property tests for round trips, the two YAML readers and edits

## Goal

The project has no property-based tests, and the contracts that fmql's edits rest on hold for every input. Add Hypothesis, with repeatable runs, and check those contracts on generated documents.

## Notes

A counterexample that shows a bug is fixed in this task, unless the fix changes documented behaviour; then the example is marked as an expected failure, and the report names the bug.

A plain value shaped like a date or number that is not a valid one is read as text with a warning. JSON turns dates into text, so the header-and-body test uses only the value types JSON can carry. Hypothesis refuses per-test fixtures such as `tmp_path`, so a test that writes files makes its own temporary folder.

## Report

- ac-1: `uv add --dev hypothesis` put `hypothesis>=6.100` in the root `[dependency-groups] dev` (pyproject.toml) and locked hypothesis 6.177.1 and sortedcontainers in uv.lock.
- ac-2: `packages/fmql/tests/conftest.py` registers and loads the `fmql` profile: `derandomize=True`, `database=None`, `deadline=None`, `max_examples=100` (ADR 0025). `pytest packages/fmql/tests/test_properties.py --hypothesis-show-statistics` reports "Stopped because settings.max_examples=100" for all 8 runs. An opt-in `fmql-wide` profile (randomized, 2000 examples) is there for wider searches; with `--hypothesis-profile=fmql-wide` the same test stops at 2000.
- ac-3: `uv run pytest packages/fmql/tests/test_properties.py --durations=0`: 8 passed in 4.13s, the calls summing to 4.09s; importing Hypothesis takes 0.08s (`python -X importtime`). The core suite is about 4.2s slower.
- ac-4: `test_parsing_and_writing_back_gives_the_same_bytes` builds documents with the `documents()` strategy and checks `parse(text).serialize() == text`, and that body, frontmatter presence and header values are those it was built from. It found two bugs, both fixed: an empty frontmatter followed by a body with a fence line was read up to that line (lazy match in `parser._fence_pattern`), and ruamel wrote a float back with its last digit truncated (`yaml_io` writes a read float back as its source text, ADR 0026).
- ac-5: `documents()` draws a BOM or none, `\n` or `\r\n`, no frontmatter, an empty one (`{}`) or a mapping, and body lines that include `---`, `--- ` and `----`, with the final line ending dropped half the time.
- ac-6: Every counterexample found is an `@example` on its test, with a comment: three fence cases and the float on the round-trip test, the invalid-value order on the readers test, the timestamp on the new-key test, and the one known bug (CRLF in the YAML shape) as an `.xfail` example. On the pre-fix code (a `HEAD` worktree first on `PYTHONPATH`), 5 of the 8 runs fail (before the later fence-guard fix) on these cases. The readers run and the two fast-write runs pass there, since they check contracts that already held.
- ac-7: `test_both_yaml_readers_read_the_same_values` writes generated mappings as block YAML with plain scalars (text, ints, hex/octal, floats, `.inf`/`.nan`, booleans, nulls, dates, timestamps in each form YAML allows, nested lists and mappings), and checks that `load_fast` and `load_round_trip` read the same values, types and key order, and report the same invalid values. Over 300 drawn texts libyaml read every one itself, giving str, int, float, bool, date, datetime, None, list and map values. A 1500-example randomized run found the readers report invalid values in different orders; that order is not part of the contract, so they are compared as a multiset and the case is kept as an example.
- ac-8: `LOOKALIKES` (`017`, `0x1F`, `1_000`, `-_`, `.5`, `12:30`, `2024-13-45`, `2024-02-30`, timestamps, `yes`, `Off`, `TRUE`, `null`, `~`, …) is drawn as plain, single-quoted and double-quoted text in the readers test, and is part of `TEXT` in every document header.
- ac-9: The readers test carries `needs_libyaml = pytest.mark.skipif(not LIBYAML, reason="PyYAML built without libyaml")`, the marker `test_yaml_io.py` uses. Run with `sys.modules["yaml._yaml"] = None`, it reports "SKIPPED … PyYAML built without libyaml".
- ac-10: `test_json_shape_keeps_body_and_header` and `test_yaml_shape_keeps_body_and_header` turn each generated document into the shape (`to_json` / `to_yaml`), rebuild it (`from_json` / `from_yaml`) and check the body byte for byte. Known bug, kept as an `.xfail` example and named in ADR 0025: the YAML shape writes the body as a `|` block (README), and YAML reads each line break in a block as LF, so a CRLF body comes back with LF line endings. Fixing it changes the documented `|` block, so the YAML test's generator leaves out bodies with a CR.
- ac-11: Both shape tests use `documents(JSON_SCALARS)` (null, booleans, ints, finite floats, text, nested lists and mappings) and check the rebuilt header with `same_value`, key order included.
- ac-12: Both shape tests check `("header" in shape) == (doc.header is not None)` and that the rebuilt packet's `has_frontmatter` matches it. Generated documents with no frontmatter, an empty one and a mapping all pass.
- ac-13: `test_setting_a_new_key_keeps_the_body_and_every_other_key`, for round-trip and fast reads and writes, sets a new key with `plan_set(...).apply()` in its own `tempfile.TemporaryDirectory`, then checks the body byte for byte and every key's value and order. It found that ruamel's `TimeStamp.__deepcopy__`, used by every edit, drops microseconds and time zone. Fixed: `yaml_io._TimeStamp` copies exactly (ADR 0026). It also showed that adding frontmatter to a document whose body opens with a fence line put a blank line before the body. Fixed: the guard in `serialize_packet` is gone (the lazy fence match reads such a file correctly), and the two tests that asked for the line now expect the body byte for byte (`test_synthesize_frontmatter_keeps_body_starting_with_fence`, `test_set_on_no_fm_keeps_body_starting_with_fence`); the property runs on those bodies, with the case as an `@example`. It also found that `plan_set(ws, targets, **assignments)` failed on a field named `ws` or `targets`. Fixed: `plan_set`, `plan_rename` and `plan_append` (and `Query.set`, `.rename` and `.append`) take their leading parameters positional-only. The edit helper calls `plan_set(...)` again, and an `@example` keeps the case.
- ac-14: `test_fast_write_of_the_same_values_leaves_the_file_unchanged`, for round-trip and fast reads, sets every key of a generated document with frontmatter to the value it has, with `apply(fast=True)`, and checks that the file's bytes are unchanged. It passes, with 1500 randomized examples too.
