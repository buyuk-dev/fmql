---
id: 0021
title: The Cypher unsupported-construct check skips quoted strings and backtick names
status: accepted
date: 2026-12-18
context_task: 0028
---

## Context

`parse_cypher` refuses constructs outside fmql's Cypher subset (`WITH`, `UNION`, `CALL`, `min(`, reverse relationships, comma-joined patterns, ...) in `_check_unsupported`, by matching regexes against the query text before the grammar parses it. It matched the raw text, so a keyword inside a quoted string, as in `WHERE n.title = "CALL me"`, got a valid query refused.

Two ways to fix it:

- Move the refusals into the grammar, as terminals and rules that raise on use. This rewrites how every refusal works, and the grammar would have to accept each construct well enough to reach the rule that names it.
- Keep the regex check, and run it on a copy of the query whose quoted text has been emptied.

## Decision

`_check_unsupported` runs on the query with quoted text blanked by `_blank_quoted` in `fmql/cypher/compile.py`: each quoted span keeps its two quotes, and what is between them is dropped. The copy is only checked, never parsed.

- Quoted text is what the grammar quotes: a `"..."` string (`ESCAPED_STRING`: one line, backslash escapes) and a `` `...` `` field name (`BACKTICK_IDENT`). One regex finds both, left to right, so a `"` inside a backtick name does not open a string, and a `` ` `` inside a string does not open a name.
- Backtick names are blanked too: a field named `` `UNION` `` is a name, not the keyword, in the same way.
- Every check sees the blanked copy, so a string such as `"a, (b) <-[c]"` no longer reads as a comma-joined pattern or a reverse relationship.
- A construct outside quoted text is refused with the same message as before.

## Consequences

- A string with no closing quote is not blanked, so a keyword after it is still refused, as before; the parser would reject the query anyway.
- The grammar has no single-quoted strings, so `'...'` is not blanked: a keyword inside it is refused as before, where the parser would otherwise fail on the quote.
