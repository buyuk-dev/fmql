---
id: '0007'
title: Regression tests for the graph viewer
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'The viewer can be tested with no network: local copies of the five scripts it loads, at the pinned versions (`cytoscape@3.30.2`, `layout-base@2.0.1`, `cose-base@2.2.0`, `cytoscape-fcose@2.2.0`, `cytoscape-cose-bilkent@4.1.0`), are in the repository with their licence files, and the tests use them in place of `cdn.jsdelivr.net` as the Decisions below settle.'
    state: open
  - id: ac-2
    text: 'A browser test harness, as the Decisions below settle, opens `examples/viewer.html` from disk in a headless browser under pytest, fails the test on any `pageerror` or console error, refuses every request that is not to a local file (so a test can never reach the network), and skips with a stated reason when the browser is not installed, as the `fmql-semantic` suite skips without sqlite-vec.'
    state: open
  - id: ac-3
    text: 'A test of the contract `cli` → `viewer` writes a `tmp_path` workspace, produces a graph file with `fmql subgraph ... --format cytoscape --ids-only` through `CliRunner`, loads it through the `file` input, and asserts: the status `<file name> — N nodes (N isolated), N edges` with the counts of that workspace; every node labelled by its `data.id` and every edge by its `data.field`; and the drop hint hidden.'
    state: open
  - id: ac-4
    text: 'Tests pin the input shapes as they behave now: a file holding only the `elements` object (`{"nodes": [...], "edges": [...]}` with `data` wrappers) loads the same graph; a file that is not JSON sets the status to `parse error: <message>` and leaves the graph already shown; and a `fmql subgraph --format raw` file, which does not fit `cy.add`, gives what it gives now (today `loadGraph` removes the old graph before `cy.add` throws, so the canvas is left empty with a `parse error:` status).'
    state: open
  - id: ac-5
    text: 'Tests of search assert: typing in `search` marks the nodes whose id contains the text, case-insensitively, with the class `match`, shows the count after the box, and gives `dim` to every element outside the matches and their direct neighbours; text that matches nothing dims every element; `Escape` clears the box, the count and the classes; `/` outside the box focuses it.'
    state: open
  - id: ac-6
    text: 'A test with a graph holding an isolated node asserts that ticking `hide isolated nodes` gives that node the class `hidden` and no other node, and that the status counted it as isolated; loading another file reapplies the search and the filter.'
    state: open
  - id: ac-7
    text: 'A test selects each of the seven `layout` choices (`fcose`, `cose-bilkent`, `cose`, `breadthfirst`, `concentric`, `grid`, `circle`) and asserts only that no page error occurs; no test asserts node positions after `fcose` or `cose-bilkent`, which are randomised, and position-dependent checks, if any, use `grid`.'
    state: open
  - id: ac-8
    text: 'Assertions read what the page shows (the status text, the search count, the hint''s visibility) and, where the canvas has no DOM, the page''s `cy` object (`cy.nodes()`, `data()`, `hasClass()`); the tests are plain `def test_<behaviour>()` functions in the place the Decisions settle, and read no clock or network.'
    state: open
  - id: ac-9
    text: 'A test command runs the viewer tests from the repository root (`make test`, or the separate target the Decisions settle), `make test` and `make lint` pass, the new test files are inside the paths `make lint` checks (or those paths are extended to them), and `examples/viewer.html` behaves for users as before unless the Decisions chose to change how it loads its scripts.'
    state: open
---

# Regression tests for the graph viewer

## Goal

Give `examples/viewer.html` its first tests, run offline in a headless browser: the `fmql subgraph --format cytoscape` contract it reads, and its load, parse-error, search, hide-isolated and layout behaviour.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `viewer`: no tests at all. Untested: opening the page, loading a `.cyjs`/`.json` file, the layout, hide-isolated and search controls, and the contract "`cli` → `viewer`" (the viewer reads `json.elements` or the top-level object, labels nodes by `data.id` and edges by `data.field`). The producing side is tested in `packages/fmql/tests/test_subgraph_formats.py` and `packages/fmql/tests/cli/test_subgraph_cmd.py`.
- Why ac-1 and ac-2 come first: the page cannot be tested as it is. It loads all five scripts from `https://cdn.jsdelivr.net/npm/…` (`examples/viewer.html` lines 48–52) and has no local copies; with the CDN blocked it draws its toolbar but loading a file does nothing (`cytoscape is not defined`; `.wanda/architecture/design.md`, "States not captured" → "Offline"). The project has no browser test tool, no JS toolchain and no `package.json` (`.wanda/architecture/stack.md`).
- The page (`examples/viewer.html`, script from line 53): `loadGraph(json, sourceName)` takes `json.elements || json`, removes the old elements, `cy.add`s the new ones, reapplies the isolated filter and the search, runs the layout and sets the status; `readFile` catches any error from `JSON.parse` or `loadGraph` into `parse error: <message>`. `applySearch` matches `n.id().toLowerCase().includes(q)`, adds `match`, and dims everything outside `matches.closedNeighborhood()`. `applyOrphanFilter` toggles `hidden` on nodes with degree 0. `cy`, the element ids `status`, `drop-hint`, `layout`, `file`, `hide-orphans`, `search` and `search-count` are what tests can reach.
- Screens and states, with screenshots: `.wanda/architecture/design.md`, "Graph viewer: `examples/viewer.html`", and `.wanda/architecture/design/viewer-*.png`. At onboarding the page was driven by Playwright 1.57.0 for Python with Chromium's headless shell, run from a scratch folder outside the repository (`uv run --no-project --with playwright==1.57.0`), at a 1280×800 viewport, loading the file through the file input.
- The sample command, from `examples/README.md` ("Visualize the graph"): `fmql subgraph "MATCH (n) RETURN n" --follow mentions --follow owner --follow contributors --follow relates_to --depth '*' --ids-only --format cytoscape -w examples/vault_1`. A test should build its own small workspace under `tmp_path` rather than read `examples/vault_1/`, so that the counts it asserts are its own.
- `make lint` checks only `packages/fmql/src`, `packages/fmql/tests`, `packages/fmql-semantic/src` and `packages/fmql-semantic/tests` (root `Makefile`). Tests placed elsewhere are not linted unless those paths are extended.
- The page is an example, not part of either package, and it is not shipped in the wheels. CI (`.github/workflows/ci.yml`) has no browser today.

## Decisions

- [ ] The browser harness: Playwright for Python under pytest, added to the root `dev` dependency group, with Chromium installed by `playwright install chromium` locally and in CI (recommended: it keeps pytest as the only test runner and is what onboarding already used on this page); or another tool, named here.
- [ ] How the tests get the scripts offline: (a) keep the page loading from the CDN and have the test answer the five CDN URLs from local copies kept with the tests (recommended: the page stays a single portable file and its behaviour for users does not change); or (b) commit the copies under `examples/` and change the page to load them, so that the viewer also works offline for users but is no longer a single file.
- [ ] Where the tests live and how they run: (a) `packages/fmql/tests/viewer/`, run by `make test` and skipped when Chromium is missing, with a CI step that installs Chromium so that CI runs them (recommended: the contract they check is with `fmql subgraph`, and they are linted with the other core tests); or (b) a separate folder and `make` target (for example `examples/tests/` and `make test-viewer`), outside `make test` and CI unless added.
