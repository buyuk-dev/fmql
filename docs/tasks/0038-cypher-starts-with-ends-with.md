---
id: 0038
title: Cypher `STARTS WITH` / `ENDS WITH` string operators
status: todo
priority: 2
created: 2026-05-17
updated: 2026-05-17
tags: [cypher, grammar, filters, ux]
depends_on: []
phase: cypher
---

## Goal

The filter layer (`packages/fmql/src/fmql/filters.py:142-151`) already implements `startswith` and `endswith` predicates, registered in `_OPS` at `filters.py:243-244` and exposed through the Python kwargs API as `field__startswith` / `field__endswith`. They are documented in the kwargs table of the README (`packages/fmql/README.md:209`).

The **Cypher grammar** does not surface them. `cmp_op` at `packages/fmql/src/fmql/cypher/grammar.lark:87` only includes `CONTAINS` and `MATCHES` from the string-predicate family. So:

```
fmql query 'MATCH (t) WHERE t.path STARTS WITH "tasks/" RETURN t.path'
```

…fails with a parser error pointing at the `S` of `STARTS`. Users must currently fall back to `MATCHES "^tasks/"`, which is heavier (regex engine, anchoring required, special-char escaping) and not what a Cypher-literate user reaches for.

Add `STARTS WITH` and `ENDS WITH` to the Cypher subset, mapping to the existing `startswith` / `endswith` filter ops. This matches Neo4j's spelling exactly (two whitespace-separated keywords) and closes a small but visible gap relative to standard Cypher.

## Acceptance criteria

- [ ] Grammar (`packages/fmql/src/fmql/cypher/grammar.lark`): `cmp_op` at line 87 accepts two new alternatives that each match a `STARTS WITH` / `ENDS WITH` keyword pair. Spelling is **two words** separated by whitespace, case-insensitive (`starts with`, `STARTS WITH`, `Starts With` all parse) — matching how Neo4j writes it and how `IS NULL` / `IS NOT EMPTY` are already handled in the grammar.
- [ ] New terminal definitions `STARTS_KW`, `ENDS_KW`, `WITH_KW` added near the other `*_KW.3` token definitions at `grammar.lark:117`. Priority `.3` matches existing string-predicate keywords.
- [ ] Compile-side mapping (`packages/fmql/src/fmql/cypher/compile.py:40-50`, the `_OP_MAP` dict): the parsed `cmp_op` keyword pair is normalized to a canonical key (e.g. `"STARTS WITH"` after upper-casing and whitespace-collapsing) and mapped to the existing filter op names `"startswith"` / `"endswith"`. The underlying `_OPS` entries are already in place — no change needed in `filters.py`.
- [ ] `cmp_op` transformer at `compile.py:390` produces the same canonical key shape that `_OP_MAP` expects, regardless of input casing or internal whitespace. Pick one normalization rule and apply it uniformly (suggest: `" ".join(str(c).upper() for c in children)` so `Starts   With` and `STARTS WITH` collapse to the same key).
- [ ] Negation via `NOT`: `WHERE NOT (t.path STARTS WITH "tasks/")` works through the existing `not_op` path with no additional grammar changes. Pin in a test.
- [ ] Combines with `AND` / `OR` like the other string predicates: `WHERE t.path STARTS WITH "tasks/" AND t.status = "done"` parses and evaluates correctly.
- [ ] Works against backtick-escaped field names (per spec 0027): `WHERE t.`` `org-path` `` STARTS WITH "tasks/"`.
- [ ] Type-honest behavior inherited from the filter layer: if the field value is not a string (e.g. an int, list, or missing), the predicate is `False` — never raises. The filter implementations already enforce this (`filters.py:145`, `filters.py:151`). Pin in a test with a packet whose target field is an int.
- [ ] Tests in `packages/fmql/tests/test_cypher.py`, alongside the existing `CONTAINS` / `MATCHES` tests around line 774:
  - Basic prefix match: a packet with `path: tasks/foo.md` matches `t.path STARTS WITH "tasks/"`; a packet with `path: notes/bar.md` does not.
  - Basic suffix match: corresponding `ENDS WITH ".md"`.
  - Case sensitivity: `STARTS WITH "Tasks/"` does **not** match `tasks/foo.md` (we mirror the case-sensitive default of `contains`; `icontains`-style case-insensitive variants are out of scope here — see "Out of scope" below).
  - Case-insensitivity of the **keyword** itself: `starts with`, `STARTS WITH`, `Starts With` all parse to the same predicate. Compare ASTs (or compiled `Predicate.op`) for identity.
  - Whitespace tolerance inside the keyword pair: `STARTS  WITH` (two spaces, or a tab) parses. `STARTSWITH` (no space) is a **parse error** — STARTS and WITH must be separate tokens, matching Cypher.
  - `NOT (... STARTS WITH ...)` works.
  - Combined with `AND` / `OR`.
  - Backtick-escaped field name + `STARTS WITH`.
  - Type-honest: non-string field value yields no match, no exception.
  - `MATCHES "^prefix"` and `STARTS WITH "prefix"` produce the same result set for a corpus where the substring contains no regex metacharacters (sanity check that the two operators agree on the easy cases).
- [ ] README updates (`packages/fmql/README.md`):
  - The `WHERE` operators block at line 164-174 gains two lines:
    ```
    STARTS WITH      — string prefix match
    ENDS WITH        — string suffix match
    ```
    placed right after `MATCHES` so the string-predicate family stays grouped.
  - One example query added to the `fmql query ...` block around line 188 demonstrating `STARTS WITH` — pick a realistic one, e.g. filtering tasks by path prefix.
  - The kwargs operator table at line 209 (`startswith`, `endswith`) is already accurate — no change.
- [ ] If `docs/tasks/0022-cypher-compatibility-divergences.md` or the README's divergence section lists `STARTS WITH` / `ENDS WITH` as missing, remove that entry (it stops being a divergence). Currently 0022 doesn't mention them, but re-check at implementation time in case a list has accreted since.
- [ ] `make format && make lint && make test` clean.

## Notes

### Grammar sketch

Two-word keyword forms — pattern matches the existing `IS NOT EMPTY` / `IS NOT NULL` predicates in the grammar:

```lark
cmp_op: EQ | NEQ | GTE | LTE | GT | LT
      | CONTAINS_KW | MATCHES_KW
      | STARTS_KW WITH_KW
      | ENDS_KW WITH_KW

STARTS_KW.3: "STARTS"i
ENDS_KW.3:   "ENDS"i
WITH_KW.3:   "WITH"i
```

The two-word form lets each keyword stay a normal token (so the lexer doesn't need a special multi-word matcher) and falls out cleanly when whitespace varies between them. Lark's default whitespace handling (`%ignore WS`) takes care of the gap.

### Compile-side mapping

Two ways to thread the two-word op through `_OP_MAP`:

1. **Stringify the children at the `cmp_op` transformer.** `compile.py:390` currently does `return str(tok)`. Adapt it to handle the multi-token case:
   ```python
   def cmp_op(self, children):
       if len(children) == 1:
           return str(children[0])
       return " ".join(str(c).upper() for c in children)
   ```
   Then `_OP_MAP` gains:
   ```python
   "STARTS WITH": "startswith",
   "ENDS WITH":   "endswith",
   ```
   `p_binop` at `compile.py:400-402` already upper-cases via `op.upper()` for alphabetic operators — confirm that `"STARTS WITH".upper() == "STARTS WITH"` (it does — string `upper()` is whitespace-preserving), so the existing lookup logic works unchanged.
2. (Less preferred.) Introduce separate `cmp_op` alternatives (`-> cmp_starts_with`, `-> cmp_ends_with`) that emit canonical strings directly. Avoids the `len(children)` branch but spreads the operator inventory across more transformer methods.

Pick option 1 — smaller diff, keeps `_OP_MAP` as the single source of truth.

### Why not a single-token `STARTSWITH` keyword

Neo4j's spelling is two words, and that's what every Cypher tutorial, IDE, and existing user query will use. Accepting `STARTSWITH` as a synonym is one of those "tiny conveniences that quietly cause real confusion" — users who learn the one-word form will then fail on the two-word form in a real Cypher engine. Don't accept it.

### Why not also add `STARTS WITH ANY [...]` / regex-style variants

Neo4j's `STARTS WITH` is strictly binary (one prefix string on the right). The filter layer is the same. List-of-prefixes matching is achievable today with `OR` chains or a `MATCHES "^(a|b|c)"` regex; adding a list variant doubles the grammar surface for a marginal ergonomic win. Out of scope.

### Watch-outs

- **Reserved-word collision.** `STARTS`, `ENDS`, `WITH` are new reserved-ish words. Verify they don't appear as common frontmatter keys in any test fixture; if they do, the test fixture's queries that use those identifiers bare will need backticks. Grep test fixtures for `^(starts|ends|with):` YAML lines before merge.
- **`WITH` ambiguity with future Cypher `WITH` clause.** Neo4j's `WITH` (projection / pipelining clause) is **explicitly unsupported** today — see `_UNSUPPORTED_KEYWORDS` at `compile.py:58`, which raises `CypherUnsupported` on `\bWITH\b`. Adding `STARTS WITH` / `ENDS WITH` to the grammar means the substring `WITH` now appears legitimately. Update `_UNSUPPORTED_KEYWORDS`: either narrow the regex to `(?<!STARTS\s)(?<!ENDS\s)\bWITH\b`, or move the `WITH` check from the pre-parse text scan into a post-parse AST-level check (cleaner — by the time we have an AST, `WITH` only appears in legitimate positions). The post-parse approach is safer; the regex lookbehinds get brittle under whitespace variation.
- **Error-message quality.** A misspelling like `STARTS_WITH` (underscore) or `STARTSWITH` (no space) should produce a parser error whose suggestion list helpfully shows `STARTS_KW` / similar — verify Lark's error formatting names the tokens sensibly. If not, consider a small custom-error hook (out of scope if Lark's default is good enough).
- **Python kwargs API.** No change — `field__startswith=value` already works through the filter layer. Don't touch it.

### Out of scope

- **Case-insensitive variants** (`ISTARTSWITH` / `STARTS WITH "..." IGNORE CASE` / similar). The filter layer doesn't have `istartswith`; if users want case-insensitive prefix matching, they use `MATCHES "(?i)^prefix"` for now. A separate task can add `istartswith`/`iendswith` to both the filter layer and the grammar if demand appears.
- **List-of-prefixes** (`STARTS WITH ANY ["a", "b"]`). Use `OR` or a regex.
- **`CONTAINS` already exists** — no change there. This task is purely additive on the prefix/suffix axis.
- **Embedding `STARTS WITH` as a sub-expression on the RHS of `+` or in list comprehensions.** `STARTS WITH` is a predicate (returns boolean, lives only in `WHERE`), not a value-producing expression. Stays that way; no change to `value_expr`.
