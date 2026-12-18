---
id: 0026
title: Round-trip floats are written back as read, and timestamps copy exactly
status: accepted
date: 2026-12-18
context_task: 0018
---

## Context

The property tests (ADR 0025) found two ways an untouched value changed when fmql wrote a file back with the round-trip writer:

- ruamel writes a float it read from its value and the layout it noted (width, precision, exponent), and truncates digits rather than rounding them: `5.563696625748313e+16` was written back as `5.563696625748312e+16`, a different number. Parsing a file and writing it back did not give the same bytes.
- ruamel's `TimeStamp.__deepcopy__` builds the copy from the year through the second only, dropping the microseconds and the time zone. Every edit deep-copies the frontmatter it changes, so a file edited with the round-trip writer had each other timestamp written back without them: `2000-01-01 00:00:00.500000+00:00` became `2000-01-01 00:00:00`.

## Decision

Both are fixed in `fmql.yaml_io`, in the round-trip loader and writer, without changing ruamel's classes for other users of ruamel:

- The constructor keeps the text each float was read from on the `ScalarFloat` (`_fmql_source`), and the representer writes that text back. A float that arithmetic produces is a plain `float` (ruamel's in-place operators return one), so it has no source text and is written as before.
- The constructor reads a timestamp into `_TimeStamp`, a `TimeStamp` whose deep copy keeps every field and the layout ruamel noted. It is written as a `TimeStamp` is.

## Consequences

- A float keeps the text it was written as, digits, underscores and case included (`1_000.50`, `1.0E+3`), where ruamel rebuilt it.
- A timestamp's text is still rebuilt from its value: `04:05:06.5` is written back as `04:05:06.500000`. Its value no longer changes, but its bytes can.
- Code that checks `type(value) is TimeStamp` no longer matches a timestamp fmql read; `isinstance` does. fmql has no such check.
