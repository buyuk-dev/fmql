---
$schema: wanda-ide/spec/2
id: 47
title: Fix the docs on fmql search -w and the + operator to match the code
status: done
priority: 2
tags:
  - tech-debt
from:
  - 0008-fix-the-fmql-readme-where-it-disagrees-with-the-code
  - 0012-fix-docs-design-md-where-it-disagrees-with-the-code
  - 0013-fix-docs-plugins-md-where-it-disagrees-with-the-code
  - 0015-say-in-docs-monorepo-md-that-fmql-semantic-is-released
  - 0016-fix-the-examples-readme-where-it-disagrees-with-the-code
  - 0017-fix-the-fmql-changelog-entries-that-were-wrong-when-written
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "plugins.md misstates fmql search -w default for indexed backends (docs/plugins.md:196). What is wrong: The rewritten `fmql search` usage says `-w, --workspace PATH Workspace root. Default: the current folder. (For scan backends, or to derive the default index location.)`, but `search_cmd` (packages/fmql/src/fmql/cli/cmd_index.py:229-238) works out an index location for an indexed backend only when `-w` is actually passed; with neither `-w` nor `--index`, `fmql search q --backend semantic` exits 2 with \"backend 'semantic' is indexed; pass --index LOCATION or --workspace\". Why it matters: The task is to make docs/plugins.md agree with the code, and this new line creates a fresh disagreement (the same one open debt 0045 records for docs/fmql-semantic.md); a reader who leaves out `-w` for an indexed backend because the doc says it defaults to the current folder gets an error. What to do: The `fmql search` block in docs/plugins.md says `-w` defaults to the current folder only for scan backends, and that an indexed backend needs `--index` or an explicit `-w` (from which it derives the default index location)."
    state: done
  - id: ac-2
    text: 'README says only mismatched types error under + (packages/fmql/README.md:295). What is wrong: The rewritten binary `+` row says "Only two values of mismatched types, such as `string + number` (a boolean adds only to a list), are an error", but `_eval_add` in cypher/expr.py raises `BinaryOpError` for any pair that is not a list on one side, str+str or number+number, so two maps or two dates also fail ("cannot add dict and dict") even though their types match. Why it matters: The row was rewritten to state exactly what `+` does; a reader trusting "only mismatched types" expects `t.meta + t.extra` on two maps, or two date fields, to work and instead gets the document skipped with an error. What to do: The `+` row says which pairs `+` accepts (a list on either side, string + string, number + number) and that any other pair, such as `string + number`, two maps or two dates, is an error for that document only.'
    state: done
description: plugins.md says fmql search's -w defaults to the current folder for every backend, but an indexed one needs --index or -w. The README's + row says only mismatched types fail, but two maps also fail.
runs:
  - 20261218T004005Z-0047-fix-the-docs-on-fmql-search-w-and-the-operator-to
---

# Fix the docs on fmql search -w and the + operator to match the code

## Goal

Pay off the tech debt the review of batch-core-docs-0008 (0008-fix-the-fmql-readme-where-it-disagrees-with-the-code, 0012-fix-docs-design-md-where-it-disagrees-with-the-code, 0013-fix-docs-plugins-md-where-it-disagrees-with-the-code, 0015-say-in-docs-monorepo-md-that-fmql-semantic-is-released, 0016-fix-the-examples-readme-where-it-disagrees-with-the-code, 0017-fix-the-fmql-changelog-entries-that-were-wrong-when-written) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/batch-core-docs-0008.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-2 of `reviews/batch-core-docs-0008.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: docs/plugins.md `fmql search` block now says `-w` defaults to the current folder for scan backends only, and an indexed backend needs `--index` or an explicit `-w`; checked against `search_cmd` in cmd_index.py.
- ac-2: packages/fmql/README.md `+` row now lists the accepted pairs (list on either side, string + string, number + number) and says any other pair, e.g. `string + number`, two maps or two dates, is an error for that document only; checked against `_eval_add`.
