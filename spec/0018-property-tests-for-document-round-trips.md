---
id: '0018'
title: Property tests for document round trips
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: '`hypothesis` is in the root `dev` dependency group (`pyproject.toml`, `[dependency-groups]`), and a settings profile loaded from `packages/fmql/tests/conftest.py` sets `derandomize=True` (or a fixed seed), `deadline=None` and a bounded `max_examples`, so that every run of `make test` tries the same inputs.'
    state: open
  - id: ac-2
    text: 'A property test builds documents from generated parts (with or without a BOM; LF or CRLF line endings; no frontmatter, an empty fence pair, or a frontmatter mapping; a body that may hold `---` lines and may end with or without a newline) and asserts that `serialize_packet(parse(text, abspath=...))` returns `text` byte for byte.'
    state: open
  - id: ac-3
    text: 'A property test generates YAML mappings of strings (including strings shaped like numbers, dates, booleans and null), integers, floats, booleans, null, dates, datetimes, and lists and mappings nested from these, and asserts that `yaml_io.load_fast` and `yaml_io.load_round_trip` read the same text to values equal under `packet.same_value` after `yaml_io.plain`; the test is skipped when PyYAML has no libyaml, as the `needs_libyaml` tests in `test_yaml_io.py` are.'
    state: open
  - id: ac-4
    text: 'A property test asserts that a generated document taken through the `{header, body}` shape and back (`serialize_packet_to` then `deserialize_to_markdown`, for both `json` and `yaml`) keeps its body byte for byte and its header values under `same_value`, for header values of the types JSON can carry (strings, numbers, booleans, null, lists, mappings), and that `header` is left out exactly when the source had no fence pair.'
    state: open
  - id: ac-5
    text: 'A property test applies an `EditPlan` that sets one new key on a generated document and asserts that the body is unchanged byte for byte and every other key keeps its value; and, with `fast=True`, that a plan setting each key to its current value leaves the file unchanged (the contract "Fast writes" in `.wanda/architecture/architecture.md`).'
    state: open
  - id: ac-6
    text: 'Each counterexample found is kept on its test as an explicit `@example`; a counterexample that shows a bug is fixed in this spec, with the example shown to fail on the code before the fix and pass after it, unless the fix would change a documented behaviour, in which case the example is marked `xfail(strict=True)` with a comment naming the bug and the Report names it for a person.'
    state: open
  - id: ac-7
    text: 'The property tests are plain `def test_<behaviour>()` functions in `packages/fmql/tests/` (for example `test_roundtrip_properties.py`), `make lint` and `make test` pass, and the core suite time pytest reports grows by no more than 10 seconds.'
    state: open
---

# Property tests for document round trips

## Goal

Give the project its first property-based tests, aimed at the contracts FMQL's edits rest on: byte-exact round trips, the fast and round-trip YAML paths reading the same values, and edits that leave untouched parts alone.

## Notes

- From `.wanda/architecture/tests.md`, "Types of tests and where they are": "There are no snapshot-file tests, no property-based tests, no performance tests, no browser tests". The round-trip tests today are golden-byte examples (`test_parser_serialize.py`, `test_edits_roundtrip.py`, `test_document_io.py`, `test_fast_write.py`, `test_yaml_io.py`) against inline text and `packages/fmql/tests/fixtures/project_pm/`.
- Why this type: the contracts are claims over every input, not a few. `.wanda/architecture/architecture.md`, "Contracts" → "Documents and workspace": `docio` ↔ disk (BOM, fence, EOL kept, byte-exact round trip of an unmodified packet), the round-trip and fast YAML paths giving the same values (fallback for tags, merge keys and duplicate keys; invalid scalars read as text), and fast writes leaving a no-change plan untouched. The two most recent code commits fixed bugs in exactly this area: `9695a88` ("Fast YAML path for reads and opt-in fast writes; fix text search and bad scalars") and `f8efead` ("Symmetric fast reads and writes; read invalid numbers and dates as text").
- Where the code is (`packages/fmql/src/fmql/`):
  - `parser.py`: `parse` (line 70), `parse_file` (line 141), `serialize_packet` (line 169).
  - `yaml_io.py`: `load_round_trip` (line 118), `dump_round_trip` (line 132), `load_fast` (line 141), `dump_fast` (line 158), `plain` (line 169), `InvalidScalarText`.
  - `packet.py`: `Packet`, `same_value` (line 43).
  - `document_io.py`: `to_obj` (line 40), `from_obj` (line 62), `deserialize_to_markdown` (line 129), `serialize_packet_to` (line 144).
  - `edits.py` / `query.py`: `EditPlan`, `Query(ws).set(...)`, `apply(confirm=False)`.
- Invalid scalars: a plain scalar shaped like a number or date that is not a valid one (`2024-13-45`) is read as its text with a warning, and is a `ParseError` with `strict`. Generators that emit plain scalars must either avoid such shapes or expect the warning (`pytest.warns`); generating mappings and dumping them with the YAML library quotes strings that would read as other types.
- JSON output turns dates into ISO strings (`serialization.json_default`), so ac-4 limits header values to the types JSON can carry.
- Hypothesis rejects function-scoped pytest fixtures such as `tmp_path` inside `@given` tests (its `function_scoped_fixture` health check). Tests that write files (ac-5) can use `tempfile.TemporaryDirectory()` inside the test body instead.
- The `needs_libyaml` marker is defined at `packages/fmql/tests/test_yaml_io.py` line 30; reuse the same condition.
- Adding `hypothesis` to the `dev` group needs one `uv sync`, which fetches it from PyPI if uv's cache does not hold it. `uv.lock` is not committed (`stack.md`).
- `make test` takes 14.57 s today, 2.98 s of it in the core suite (`tests.md`, "How long the run took"); ac-7 keeps the full run well inside the time a landing allows.
- The coverage stage's `spec/0001-regression-tests-for-docio.md` adds example tests for `docio` (frontmatter that is valid YAML but not a mapping); this spec does not repeat them.
