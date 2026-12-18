---
task: batch-debt-tooling-0054
verdict: approve
updated: 2026-12-18
reviews: 1
reviewed: 0ae78325c7120d56c310a2c72150aee775b1becc
ac:
  - id: review-1
    text: "fmql-first rule sits after the release steps (docs/monorepo.md:63). What is wrong: The paragraph saying a plugin release that relies on unreleased fmql needs an fmql release and a raised `fmql>=` floor first comes after step 7 of the ordered list. The next paragraph tells an agent to prepare a release by doing steps 1 to 3. ADR 0034 says the flow names this step 'where a release is prepared', but it doesn't. Why it matters: ADR 0034 makes this documented step the only safeguard: release-check passes either way, and PyPI never takes a version twice. A person or agent following the numbered steps 1 to 3 can bump, add the CHANGELOG entry and pass the check without reaching the rule. What to do: The release flow puts the check (does the plugin rely on fmql changes not on PyPI? then release fmql first and raise the floor) inside the ordered steps before 'Bump the version', for example as a first step or part of step 1, so steps 1 to 3 cover it."
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 3
    class: nit
    action: file
    round: 1
---

# Review of batch-debt-tooling-0054

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
