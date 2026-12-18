---
id: 0025
title: Property tests run a fixed profile, and keep what they find as examples
status: accepted
date: 2026-12-18
context_task: 0018
---

## Context

fmql's edits rest on contracts that should hold for every document: parsing and writing back gives the same bytes, the fast and round-trip YAML readers read the same values, the `{header, body}` shape keeps a document's body and header, and an edit changes only what it sets. Hypothesis (`packages/fmql/tests/test_properties.py`) checks them on generated documents.

By default Hypothesis picks new random inputs on each run, replays earlier failures from a `.hypothesis/` database, and fails an example that runs longer than 200 ms. A suite run would then depend on the machine's history and its speed, and the property tests would take an unbounded share of it.

## Decision

`packages/fmql/tests/conftest.py` registers and loads the `fmql` profile: `derandomize=True` (inputs come from a hash of each test, so every run tries the same ones), `database=None` (no replayed failures, no `.hypothesis/` folder), `deadline=None` (the tests check results, not speed) and `max_examples=100`. The six property tests, eight runs with their parameters, add about 4 seconds to the core suite. A second profile, `fmql-wide` (new inputs each run, 2000 examples), searches further on demand: `pytest --hypothesis-profile=fmql-wide`.

Each counterexample found is kept on its test as an `@example`, with a comment that names what it showed. A bug it shows is fixed in the same change, unless the fix would change documented behaviour; then the example is marked `.xfail(raises=AssertionError, reason=...)` and the generator leaves out that case, so the property still runs on the rest. These are kept that way:

- The YAML shape writes the body as a `|` block (README), and YAML reads each line break in a block as LF, so a CRLF body comes back with LF line endings.
- The round-trip writer's own spellings of hand-written values (a null written empty, a boolean in lowercase, a tab in single-quoted text, an escape in double-quoted text, a list or mapping in a list item), kept as examples and listed in [ADR 0035](0035-hand-written-values-keep-their-text-on-write.md).

The documents are built from parts (byte order mark, line endings, no, empty or mapping frontmatter, body lines with fences in them), with the mapping written by the round-trip writer. The round-trip property also draws hand-written frontmatter (ADR 0035), so it builds its documents both from the writer's output and from hand-written values. The readers test writes its own block YAML instead, so its scalars are plain: a writer would quote the text that looks like a number, date, boolean or null, and neither reader would have to resolve it.

## Consequences

- A run that passes once passes again on the same code; a new counterexample shows up only when the code, a test, Hypothesis or Python changes.
- 100 examples per test is a sample, not a proof: a rarer counterexample is left for an `fmql-wide` run to find. A wider run, of 1500 examples per test, found the readers' order of invalid values to differ (kept as an example; the test compares them as a multiset, since their order is not part of the contract).
- The expected failures pass the suite until they are fixed; once one is, Hypothesis fails its example as passing unexpectedly, and the mark and the filter in its test come off.
