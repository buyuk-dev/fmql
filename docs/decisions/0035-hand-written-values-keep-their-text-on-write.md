---
id: 0035
title: Hand-written numbers and timestamps keep their text on write; a few spellings do not
status: accepted
date: 2026-12-18
context_task: 0055
---

## Context

Every edit writes a file's whole frontmatter again with ruamel.yaml's round-trip writer, so whatever that writer changes reaches fields the edit never touched. The round-trip property (`test_parsing_and_writing_back_gives_the_same_bytes`, ADR 0025) only ever saw frontmatter the writer had written itself, so it could not see what the writer does to YAML written by hand. Fed the readers test's hand-written values, it found that ruamel writes a value back from what it read, not from how it was written:

- numbers: `+12` becomes `12`, `-0` becomes `0`, `-.Inf` becomes `-.inf`, `.NaN` becomes `.nan` (a float's digits were already kept, by the text it was read from);
- timestamps: written as `isoformat`, so `2024-01-01t10:00:00.5` becomes `2024-01-01T10:00:00.500000`, `2024-01-01  10:00:00` loses a space and ` Z` its space;
- nulls: `null`, `Null`, `NULL` and `~` become empty (`a:`), and an empty list item `-` becomes `- `;
- booleans: `True`, `TRUE`, `False` and `FALSE` become lowercase;
- quoted text: single-quoted text with a tab is written double-quoted with `\t`; an escape in double-quoted text (`"é"`) is written as its character;
- layout: a list or mapping in a list item that starts on the next line is written on the dash's line (`-` then `  b: 1` becomes `- b: 1`).

## Decision

- **Numbers and timestamps keep their text.** The round-trip reader keeps on every int, float and timestamp it reads the text it was read from, and the writer writes that text back (`yaml_io`, the rule floats already had). A value that cannot hold the text is made a ruamel scalar that can: an int not written as Python writes it becomes a `ScalarInt`, ruamel's infinity and NaN a `ScalarFloat`, a timestamp read as a plain `datetime` (no `T`, no time zone) a timestamp. A value an edit computes is a new object, with no text, and is written as before. The text is the value's own: these types are immutable, so it cannot go stale.
- **The other changes stay, as expected failures.** A null or a boolean is a Python singleton with no room for its spelling, an escape's text is gone once the scanner has read it, and the layout of a list item is the writer's: keeping them would take a record of each spelling on its parent mapping or list, carried through every copy an edit makes. Each is kept on the round-trip property as an `@example` marked `xfail` with a reason that names it, and the hand-written generator leaves it out (ADR 0025): it writes no respelled null or boolean, no tab in single quotes, and no null and no non-empty list or mapping as a list item.
- The round-trip property draws its frontmatter from both the writer's output and the hand-written values, and the README's Formatting paragraph names each change that stays.

## Consequences

- An edit keeps every hand-written number and timestamp in its untouched fields as it was written; 20,000 sampled hand-written frontmatters, with the cases above left out, come back byte for byte.
- `a: null` still becomes `a:` and `done: True` becomes `done: true` on the first edit of a file. Fixing either flips its expected failure to an unexpected pass, and the mark and the generator's filter come off.
- More round-trip values are ruamel scalar types (`ScalarInt`, `ScalarFloat`, timestamps) than before; `plain()` turns them into plain Python values as it did.
