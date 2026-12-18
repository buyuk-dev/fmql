---
$schema: wanda-ide/spec/2
id: 55
title: Make the round-trip property test cover hand-written YAML values
status: done
priority: 2
tags:
  - tech-debt
from: 0018-add-property-tests-for-round-trips-the-two-yaml-readers-and-edits
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Round-trip property sees only the writer's own output (packages/fmql/tests/test_properties.py:119). What is wrong: `documents()` writes every generated frontmatter with `dump_round_trip`, so the parse-and-write-back test only checks that ruamel's own output survives another pass. It never sees hand-written YAML. Fed the readers test's hand-written values (`yaml_text(mappings(SCALAR_TOKENS))`), parse then serialize turns `a: null` and `a: ~` into `a:`, `-.Inf` into `-.inf`, `2024-01-01t10:00:00.5` into `2024-01-01T10:00:00.500000`, and a nested list `-\\n - x` into `- - x`. Why it matters: Real files are hand-written, and every edit writes the whole frontmatter again. So these byte changes reach untouched fields in every `fmql update`, yet the property meant to guard the round-trip contract cannot see them. What to do: The round-trip property also builds frontmatter from hand-written YAML values (the readers test's generator). Each byte change it finds is fixed, or kept as an `@example` marked xfail and named, as ADR 0025 says."
    state: done
  - id: ac-2
    text: 'Readers test can quietly compare ruamel with itself (packages/fmql/tests/test_properties.py:227). What is wrong: `test_both_yaml_readers_read_the_same_values` reads with `load_fast`, which falls back to the round-trip reader without a word when `yaml_libyaml.load` raises `Unsupported`. Nothing in the test checks that libyaml did the reading. Why it matters: If libyaml came to refuse the generated texts, the test would compare ruamel with ruamel and still pass, so the readers contract would go unchecked. Today only a manual check by the builder shows that libyaml reads them. What to do: The test reads the fast side with `yaml_libyaml.load(text, fast_invalid)`, so a text libyaml refuses fails the test instead of passing quietly.'
    state: done
  - id: ac-3
    text: "README misstates what the structured form keeps (packages/fmql/README.md:706). What is wrong: The round-trip fidelity paragraph says CRLF line endings and a missing final newline are changed to LF and to a final newline on the way back. In fact JSON keeps a CRLF body byte for byte but writes the fence lines with LF, giving mixed endings (`---\\na: 1\\n---\\nx\\r\\ny\\r\\n`), and both JSON and YAML keep a missing final newline. The new property tests depend on this behaviour. Why it matters: Users get wrong guidance on what `fmql serialize`/`deserialize` keep, and the docs contradict the tests this task added. What to do: The paragraph says what each form does: JSON keeps the body's bytes, CRLF included, with LF fences; YAML turns CRLF into LF; both keep a missing final newline."
    state: done
  - id: ac-4
    text: 'append with ws/targets fields is not asserted (packages/fmql/tests/test_edits_plan.py:25). What is wrong: test_plan_set_and_rename_take_fields_named_ws_and_targets calls plan_append(ws, ["a.md"], ws=1, targets=2) and checks nothing about the plan, and no test covers Query.append with such field names. Why it matters: The fix made plan_append and Query.append positional-only too, but removing the `/` from either would still pass the suite, so the guard against the TypeError is not pinned for append. What to do: A test applies plan_append and Query.append with fields named ws and targets (on list-valued fields) and asserts the resulting frontmatter, failing with a TypeError if the `/` is removed.'
    state: done
description: The round-trip property only parses YAML that fmql wrote itself, but every edit rewrites hand-written frontmatter, so byte changes reach real files unseen.
batch: debt-core
runs:
  - 20261218T193304Z-batch-debt-core-0052
---

# Make the round-trip property test cover hand-written YAML values

## Goal

Pay off the tech debt the review of 0018-add-property-tests-for-round-trips-the-two-yaml-readers-and-edits left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-3 of `reviews/0018.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-4 of `reviews/0018.md`; the reviewer answered yes to: introduced, own-code.
- ac-3: review-5 of `reviews/0018.md`; the reviewer answered yes to: none.
- ac-4: review-9 of `reviews/0018.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: `test_parsing_and_writing_back_gives_the_same_bytes` now draws frontmatter from `written(YAML_SCALARS) | hand_written()`. `hand_written()` is the readers test's generator (`yaml_text` over SCALAR_TOKENS) without the spellings the writer does not keep. Fixed in yaml_io: every int, float and timestamp the round-trip reader reads keeps its source text, and the writer writes it back (`+12`, `-0`, `-.Inf`, `.NaN`, `2024-01-01t10:00:00.5`, `2024-01-01  10:00:00`, ` Z`), kept as plain `@example`s. Those examples fail on the old yaml_io (`a: +12` came back `a: 12`, `-.Inf` as `-.inf`) and pass on the new one. Kept as named xfail examples, and left out of the generator: RESPELLED_NULL (`~`/`null` written empty, `-` as `- `), RESPELLED_BOOLEAN, RESPELLED_TAB (single-quoted tab), RESPELLED_ESCAPE (`\u00e9`) and COMPACT_LIST_ITEMS. Recorded in new ADR 0035, ADR 0025's list of kept failures, and the README Formatting paragraph. Checks: default profile passes; one `--hypothesis-profile=fmql-wide` run passes; a 20,000-example sample of `hand_written()` found no byte change; the 377 tests selected by `-k "yaml or float or timestamp or datetime or date or round_trip or fast or invalid or inf or serialize or anchor"` pass.
- ac-2: `test_both_yaml_readers_read_the_same_values` reads the fast side with `yaml_libyaml.load(text, fast_invalid)` directly, not `load_fast`, so text libyaml refuses raises `Unsupported` and fails the test. Passes (libyaml reads every generated text).
- ac-3: The README's structured-form Round-trip fidelity bullet now says JSON keeps the body's bytes, CRLF included, with LF fence and frontmatter lines (mixed endings, `---\na: 1\n---\nx\r\ny\r\n`); YAML turns CRLF into LF; both keep a missing final newline; both drop a BOM. Checked by running `to_json`/`from_json` and `to_yaml`/`from_yaml` on CRLF, missing-newline and BOM documents.
- ac-4: New `tests/test_edits_plan.py::test_plan_append_takes_fields_named_ws_and_targets` (list fields `ws`, `targets`; asserts `{'ws': [1, 10], 'targets': [2, 20]}`) and `tests/test_query_edits.py::test_append_through_query_takes_fields_named_self_ws_and_targets` (`Query(ws).append(self=9, ws=10, targets=20)`; asserts the file on disk). Removing the `/` from `plan_append` or `Query.append` makes them fail with `TypeError: ... got multiple values for argument 'ws'` / `'self'` (checked, then restored). The bare `plan_append` call in the set/rename test is gone.
