---
name: 'fmql'
description: 'A graph query engine and editor over directories of markdown files with YAML frontmatter, shipped to PyPI as a Python package and CLI (fmql) with a plugin system for search backends such as fmql-semantic.'
runtime: 'Python 3.11 (uv)'
test_command: 'make test'
checks: ['uv run black --check packages/fmql/src packages/fmql/tests packages/fmql-semantic/src packages/fmql-semantic/tests', 'make lint']
architecture: .wanda/architecture/
---

## Workspace structure

- packages/ — the uv workspace members, one PyPI package each
  - packages/fmql/ — core package `fmql`: library, Cypher engine, search plugin API, CLI
    - packages/fmql/src/fmql/ — library modules (components docio, workspace, query)
    - packages/fmql/src/fmql/cypher/ — Cypher-subset grammar, parser, executor (component cypher)
    - packages/fmql/src/fmql/search/ — search plugin protocols, registry, conformance helpers, grep backend (component search)
    - packages/fmql/src/fmql/cli/ — the `fmql` command, one `cmd_*.py` per command (component cli)
    - packages/fmql/tests/ — core tests; `cli/` and `search/` subfolders, `fixtures/project_pm/` sample tree
    - packages/fmql/skills/fmql/ — agent skill describing the CLI; `references/semantic.md` covers semantic search
  - packages/fmql-semantic/ — plugin package `fmql-semantic`: the `semantic` hybrid search backend (component semantic)
    - packages/fmql-semantic/src/fmql_semantic/ — backend, config, embeddings, rerank, retrieval
    - packages/fmql-semantic/src/fmql_semantic/storage/ — SQLite index schema, connection, writer
    - packages/fmql-semantic/tests/ — plugin tests; `fakes/` stands in for LiteLLM
    - packages/fmql-semantic/tests_live/ — opt-in live tests against a real embedding model, run by `make test-live`, not by `make test`
- docs/ — cross-package design documents (`design.md`, `plugins.md`, `fmql-semantic.md`, `monorepo.md`, `roadmap.md`)
  - docs/tasks/ — task specs, `NNNN-<slug>.md`
  - docs/decisions/ — ADRs, `NNNN-<slug>.md`
  - docs/changelog/ — archived `STATUS.md` reports of finished tasks
- examples/ — `vault_1/` sample vault, and `viewer.html` graph viewer (component viewer)
- .github/actions/ — `check-package`, the composite action that `ci.yml` and the publish workflows use to run the package checks
- .github/workflows/ — CI (`ci.yml`) and tag-driven PyPI publishing (`publish-core.yml`, `publish-semantic.yml`)
- scripts/ — repository tooling: `release_check.py` behind `make release-check`, with its tests in `scripts/tests/`
- spec/ — Wanda IDE task folder: draft specs filed by onboarding (`NNNN-<slug>.md`)
- .wanda/ — Wanda IDE: `architecture/` holds the maps; `runs/` and `server/` are its own state
- .venv/, dist/, UNKNOWN.egg-info/ — local, gitignored: the uv environment and old build leftovers
