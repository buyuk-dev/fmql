---
id: '0002'
title: Regression tests for workspace
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'A test builds a `Workspace` over a `tmp_path` tree holding `a.md` and `.x/y.md` (a file in a hidden folder) and asserts that both are packets, with the id `.x/y.md` in POSIX form, and that `Query(ws).ids()` returns both in packet-id order.'
    state: open
  - id: ac-2
    text: 'A library test pins the resolver order in a Cypher MATCH relation: with `WORKSPACE.md` binding a field to one resolver (for example `fmql: {resolvers: {depends_on: id}}`) and `Workspace(default_resolver=...)` set to another, `compile_cypher(''MATCH (a)-[:depends_on]->(b) RETURN a, b'', ws)` returns the rows the `WORKSPACE.md` resolver gives, not those of the default resolver.'
    state: open
  - id: ac-3
    text: 'A CLI test runs `fmql query ''MATCH (a)-[:depends_on]->(b) RETURN a, b'' --resolver uuid` on a workspace whose `WORKSPACE.md` binds `depends_on` to `id`, where the values resolve to different packets under `id` and `uuid`, and asserts the rows `id` gives, with a comment that `packages/fmql/README.md` says `--resolver` takes precedence and that the code is what holds (`.wanda/architecture/architecture.md`, "Where the documents and the code differ").'
    state: open
  - id: ac-4
    text: 'A CLI test runs `fmql update ''MATCH (a)-[:depends_on]->(b) SET b.flag = true'' --resolver uuid --dry-run` on the same workspace and asserts that the diff on stdout edits the packet the `WORKSPACE.md` resolver (`id`) picks, and that nothing is written.'
    state: open
  - id: ac-5
    text: 'A CLI test pins what `fmql update --resolver` sets when `WORKSPACE.md` binds nothing: on a workspace whose `depends_on` values are uuids, `fmql update ''MATCH (a)-[:depends_on]->(b) SET b.flag = true'' --resolver uuid --dry-run` diffs the uuid-resolved packet, and the same command without `--resolver` (default `path`) changes nothing (`0 changed` in the summary).'
    state: open
  - id: ac-6
    text: 'The new tests are plain `def test_<behaviour>()` functions: library tests in `packages/fmql/tests/test_workspace.py` and `packages/fmql/tests/test_config.py` (or `test_resolvers.py`), CLI tests in `packages/fmql/tests/cli/test_query_cmd.py` and `packages/fmql/tests/cli/test_update_cmd.py`; workspaces are written under `tmp_path` (the `make_workspace` fixture where it fits), every write-capable command passes `--dry-run` or `--yes`, and no test reads the clock, randomness or the network.'
    state: open
  - id: ac-7
    text: '`make test` and `make lint` pass from the repository root, and no file under `packages/fmql/src/` changed.'
    state: open
---

# Regression tests for workspace

## Goal

Pin the `workspace` behaviour no test covers: scanning hidden folders, and which resolver wins in a Cypher MATCH relation and under `fmql update --resolver`.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `workspace`:
  - the `Workspace` glob also scans files in hidden folders (`.x/y.md`); no test has a hidden folder;
  - in a Cypher MATCH relation a field's resolver from `WORKSPACE.md` wins over `--resolver`; only the `--follow` case, where `--resolver` wins, is tested (`packages/fmql/tests/cli/test_query_cmd.py::test_query_cli_resolver_overrides_workspace_md_binding`, line 588, is a good model for the workspace it builds);
  - `fmql update --resolver`, which sets the workspace's `default_resolver`, has no test.
- The contract, from `.wanda/architecture/architecture.md` ("Contracts" → "`workspace` → resolvers"): the resolver that applies is the first that is set of (1) an explicit `resolver=` argument, (2) `workspace.resolvers[field]` (the `Workspace(resolvers=)` kwarg, then `WORKSPACE.md`'s `resolvers`), (3) `workspace.default_resolver` (the kwarg, then `WORKSPACE.md`'s `default_resolver`, then `path`). `--resolver` sets the workspace's `default_resolver` on `query` and `update`, plus the explicit resolver for `--follow` on `query`. So in a MATCH relation rule 2 beats `--resolver`; this was checked by running it at onboarding.
- `packages/fmql/README.md` says `--resolver` takes precedence over `WORKSPACE.md`. That is a disagreement between the README and the code, recorded in `architecture.md`. Test the code as it behaves now and name the disagreement in a comment; do not change the README or the code here.
- `fmql update` builds its workspace in `packages/fmql/src/fmql/cli/cmd_update.py` (around line 51): `Workspace(ws_root, default_resolver=resolver_by_name(resolver) if resolver else None, ...)`.
- `WORKSPACE.md` here is fmql's own config file name; in a test it is a file the test writes under `tmp_path`, and it is also scanned as a packet (contract "`WORKSPACE.md` is also a packet"). Expect it among the packets when asserting packet lists.
- `edges.py` has no test file of its own but is exercised through the traversal and subgraph tests; that is not a gap.
- Test conventions (`tests.md`, "Frameworks"): pytest, plain functions, `CliRunner` for the CLI, `make_workspace` in `packages/fmql/tests/conftest.py`.
- `fmql update --diagnose` is in the spec for the CLI (`0005-regression-tests-for-the-fmql-cli`), not here.
