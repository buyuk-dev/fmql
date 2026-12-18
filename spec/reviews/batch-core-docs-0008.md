---
task: batch-core-docs-0008
verdict: approve
updated: 2026-12-18
reviews: 1
reviewed: 90a31a2995e61405926f75d918ae393dd4620859
ac:
  - id: review-1
    text: "plugins.md misstates fmql search -w default for indexed backends (docs/plugins.md:196). What is wrong: The rewritten `fmql search` usage says `-w, --workspace PATH Workspace root. Default: the current folder. (For scan backends, or to derive the default index location.)`, but `search_cmd` (packages/fmql/src/fmql/cli/cmd_index.py:229-238) works out an index location for an indexed backend only when `-w` is actually passed; with neither `-w` nor `--index`, `fmql search q --backend semantic` exits 2 with \"backend 'semantic' is indexed; pass --index LOCATION or --workspace\". Why it matters: The task is to make docs/plugins.md agree with the code, and this new line creates a fresh disagreement (the same one open debt 0045 records for docs/fmql-semantic.md); a reader who leaves out `-w` for an indexed backend because the doc says it defaults to the current folder gets an error. What to do: The `fmql search` block in docs/plugins.md says `-w` defaults to the current folder only for scan backends, and that an indexed backend needs `--index` or an explicit `-w` (from which it derives the default index location)."
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-2
    text: 'README says only mismatched types error under + (packages/fmql/README.md:295). What is wrong: The rewritten binary `+` row says "Only two values of mismatched types, such as `string + number` (a boolean adds only to a list), are an error", but `_eval_add` in cypher/expr.py raises `BinaryOpError` for any pair that is not a list on one side, str+str or number+number, so two maps or two dates also fail ("cannot add dict and dict") even though their types match. Why it matters: The row was rewritten to state exactly what `+` does; a reader trusting "only mismatched types" expects `t.meta + t.extra` on two maps, or two date fields, to work and instead gets the document skipped with an error. What to do: The `+` row says which pairs `+` accepts (a list on either side, string + string, number + number) and that any other pair, such as `string + number`, two maps or two dates, is an error for that document only.'
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
---

# Review of batch-core-docs-0008

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
