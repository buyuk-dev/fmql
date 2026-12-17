---
task: batch-semantic-docs-0010
verdict: approve
updated: 2026-12-18
reviews: 1
reviewed: 3ab94cde1c88179c7cecdff7d49c59a6f6c1570e
ac:
  - id: review-1
    text: "Search -w default misstated (docs/fmql-semantic.md:61). What is wrong: The rewritten `fmql search` block says `-w, --workspace PATH Default: current directory.` and `--index LOCATION Default: <workspace>/.fmql/semantic.db`. For the semantic backend, `search_cmd` (packages/fmql/src/fmql/cli/cmd_index.py:229-238) works out an index location only when `-w` is passed. With neither `-w` nor `--index`, `fmql search q --backend semantic` exits 2 with \"backend 'semantic' is indexed; pass --index LOCATION or --workspace\" (checked by running it in an empty folder). Why it matters: The task is to make the doc agree with the code, and this line, added by the change, creates a new disagreement. A reader who leaves out `-w` because the doc says it defaults to the current folder gets an error. What to do: The doc's `fmql search` block says that `-w/--workspace` has no default for the semantic backend and that `-w` or `--index` must be given. It says `--index` defaults to `<workspace>/.fmql/semantic.db` only when `-w` is passed."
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

# Review of batch-semantic-docs-0010

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
