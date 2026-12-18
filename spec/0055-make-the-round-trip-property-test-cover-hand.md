---
$schema: wanda-ide/spec/2
id: 55
title: Make the round-trip property test cover hand-written YAML values
status: todo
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
    state: open
  - id: ac-2
    text: 'Readers test can quietly compare ruamel with itself (packages/fmql/tests/test_properties.py:227). What is wrong: `test_both_yaml_readers_read_the_same_values` reads with `load_fast`, which falls back to the round-trip reader without a word when `yaml_libyaml.load` raises `Unsupported`. Nothing in the test checks that libyaml did the reading. Why it matters: If libyaml came to refuse the generated texts, the test would compare ruamel with ruamel and still pass, so the readers contract would go unchecked. Today only a manual check by the builder shows that libyaml reads them. What to do: The test reads the fast side with `yaml_libyaml.load(text, fast_invalid)`, so a text libyaml refuses fails the test instead of passing quietly.'
    state: open
  - id: ac-3
    text: "README misstates what the structured form keeps (packages/fmql/README.md:706). What is wrong: The round-trip fidelity paragraph says CRLF line endings and a missing final newline are changed to LF and to a final newline on the way back. In fact JSON keeps a CRLF body byte for byte but writes the fence lines with LF, giving mixed endings (`---\\na: 1\\n---\\nx\\r\\ny\\r\\n`), and both JSON and YAML keep a missing final newline. The new property tests depend on this behaviour. Why it matters: Users get wrong guidance on what `fmql serialize`/`deserialize` keep, and the docs contradict the tests this task added. What to do: The paragraph says what each form does: JSON keeps the body's bytes, CRLF included, with LF fences; YAML turns CRLF into LF; both keep a missing final newline."
    state: open
  - id: ac-4
    text: 'append with ws/targets fields is not asserted (packages/fmql/tests/test_edits_plan.py:25). What is wrong: test_plan_set_and_rename_take_fields_named_ws_and_targets calls plan_append(ws, ["a.md"], ws=1, targets=2) and checks nothing about the plan, and no test covers Query.append with such field names. Why it matters: The fix made plan_append and Query.append positional-only too, but removing the `/` from either would still pass the suite, so the guard against the TypeError is not pinned for append. What to do: A test applies plan_append and Query.append with fields named ws and targets (on list-valued fields) and asserts the resulting frontmatter, failing with a TypeError if the `/` is removed.'
    state: open
description: The round-trip property only parses YAML that fmql wrote itself, but every edit rewrites hand-written frontmatter, so byte changes reach real files unseen.
batch: debt-core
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
