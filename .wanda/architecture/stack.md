# Stack

FMQL is a graph query engine and editor over directories of markdown files with YAML frontmatter. It ships to PyPI as a Python library and a CLI (`fmql`). Its search backends are plugins. The repository is a uv workspace (a monorepo) with two Python packages, each with its own `pyproject.toml`, version, README and CHANGELOG:

| Directory | PyPI name | Import name | Version | What it is |
|---|---|---|---|---|
| `packages/fmql/` | `fmql` | `fmql` | 0.3.0 | Core: library, CLI, Cypher-subset query engine, the search plugin protocol and the built-in `grep` backend |
| `packages/fmql-semantic/` | `fmql-semantic` | `fmql_semantic` | 0.1.3 | Plugin: hybrid semantic search backend (dense embeddings + BM25 + RRF fusion + optional rerank) |

Each package uses a `src/` layout (`packages/<pkg>/src/<import_name>/`) with its tests in `packages/<pkg>/tests/`. The root `pyproject.toml` is a virtual workspace root. It has no `[project]` table and holds only the workspace members (`packages/*`), the `dev` dependency group, and the black and ruff settings.

## Languages and versions

- **Python**, the only implementation language.
  - Both packages declare `requires-python = ">=3.11"`, and their classifiers list 3.11, 3.12 and 3.13.
  - `.python-version` pins `3.11`. CI (`.github/workflows/ci.yml`) runs on Python 3.11 only, and so do the publish workflows.
  - The local `.venv` is CPython 3.11.15 (created by uv 0.7.2 from Homebrew's `python@3.11`).
  - black and ruff both target `py311`.
  - Nothing tests 3.12 or 3.13, so whether the code runs on them could not be confirmed.
- **Lark grammar (EBNF)**: `packages/fmql/src/fmql/cypher/grammar.lark` defines the Cypher subset that `fmql query` and `fmql update` accept.
- **Markdown with YAML frontmatter**: the data format FMQL works on. It is also used in the test fixtures (`packages/fmql/tests/fixtures/project_pm/`), the example vault (`examples/vault_1/`), the agent skill files (`packages/*/skills/*/SKILL.md`) and the docs (`docs/`).
- **HTML/JS**: `examples/viewer.html` is a single standalone page that loads cytoscape.js from a CDN to view `fmql subgraph --format cytoscape` output. It has no JS toolchain, no `package.json` and no build.
- **YAML**: the GitHub Actions workflows in `.github/workflows/`.

## Frameworks and libraries

Versions are given as declared in the manifests, with the resolved version from the local `uv.lock` and `.venv` in parentheses. The two sources agree. `uv.lock` is not committed (see "Package and build tools"), so CI may resolve different versions.

### `fmql` (core): `packages/fmql/pyproject.toml`

- **ruamel.yaml >=0.18** (0.19.1): the default, format-preserving round-trip YAML reader and writer. Edits keep comments, key order and quoting on fields they don't touch.
- **PyYAML >=6.0** (6.0.3): the `--fast` read/write path, using libyaml's C parser and emitter, in `packages/fmql/src/fmql/yaml_libyaml.py`.
  - It is used only when PyYAML was built with libyaml (`yaml.__with_libyaml__`). Otherwise the fast path falls back to the round-trip code.
  - `packages/fmql/src/fmql/yaml_io.py` chooses between the two paths.
- **Typer >=0.12** (0.24.1, which brings Click 8.3.2 and Rich 15.0.0): the CLI.
  - The app is `packages/fmql/src/fmql/cli/main.py` and the console script is `fmql = "fmql.cli.main:app"`.
  - One module per command: `packages/fmql/src/fmql/cli/cmd_*.py`.
  - Commands: `query`, `describe`, `update`, `subgraph`, `search`, `index`, `list-backends`, `serialize`, `deserialize`, `version`.
- **Lark >=1.1** (1.3.1): parses the Cypher subset with an Earley parser built in `packages/fmql/src/fmql/cypher/compile.py` from `grammar.lark`.
- Apart from these four, core uses only the standard library.

**Plugin system:**
- Search backends register under the Python entry-point group `fmql.search_index`, which `packages/fmql/src/fmql/search/registry.py` discovers through `importlib.metadata.entry_points`.
- The protocols (`ScanSearch`, `IndexedSearch`) are in `packages/fmql/src/fmql/search/protocol.py` and the shared types in `search/types.py`.
- `search/conformance.py` is a conformance helper that backends' tests reuse.
- Core registers `grep = "fmql.search.backends.grep:GrepBackend"`.
- The design is in `docs/plugins.md`.

**Workspace config:**
- FMQL reads an `fmql:` block from `WORKSPACE.md` at a workspace's root (`packages/fmql/src/fmql/config.py`), with keys such as `diagnose` and the directory-link index list.
- It also lists `WORKSPACE.md` first among the index files a directory link resolves to.
- This is the same file name Wanda IDE uses at this repository's root. The repository's own `WORKSPACE.md` has no `fmql:` key.

### `fmql-semantic` (plugin): `packages/fmql-semantic/pyproject.toml`

- **fmql >=0.3.0**: during development it resolves to the workspace copy (`[tool.uv.sources] fmql = { workspace = true }`).
- **litellm >=1.40** (1.83.0): embedding and rerank calls (`litellm.aembedding`, `litellm.arerank`), and through them any provider LiteLLM supports.
- **apsw >=3.42** (3.53.1.0): all SQLite access goes through a narrow shim that mimics stdlib `sqlite3`, `packages/fmql-semantic/src/fmql_semantic/_sqlite.py`. The shim begins a transaction lazily on the first data-changing statement; ADR `docs/decisions/0020-sqlite-shim-lazy-begin-on-dml.md` explains why.
- **sqlite-vec >=0.1.6** (0.1.9): the vector-search SQLite extension. Sparse retrieval uses SQLite FTS5 (BM25). Storage code is in `packages/fmql-semantic/src/fmql_semantic/storage/`.
- **tqdm >=4** (4.67.3): optional, through the extra `progress`. It is imported lazily in `fmql_semantic/progress.py` and is a no-op when tqdm is missing.
- Configuration:
  - Read from `FMQL_EMBEDDING_*` and `FMQL_RERANKER_*` environment variables, a dotenv file, or `--option KEY=VALUE` flags (`fmql_semantic/config.py`).
  - The dotenv parser is the package's own (`fmql_semantic/dotenv.py`), not python-dotenv.
  - The README for this package lists the variables.
- Registers `semantic = "fmql_semantic:SemanticBackend"` in `fmql.search_index`.

### Development dependencies: root `pyproject.toml`, group `dev`

- pytest >=8 (9.0.3)
- pytest-cov >=5 (7.1.0, which brings coverage 7.13.5)
- black >=24 (26.3.1)
- ruff >=0.5 (0.15.11)

The repository has no type checker (no mypy or pyright config or dependency; `.gitignore` lists `.mypy_cache/`, but nothing uses mypy), no pre-commit config, no tox or nox, no Dockerfile and no scripts folder.

## Package and build tools

- **uv** is the package manager and environment tool, run as a workspace (`[tool.uv.workspace] members = ["packages/*"]`).
  - `uv sync` at the root installs both packages editable into `.venv/`, together with the `dev` group, which uv includes by default.
  - The local uv is 0.7.2. CI installs uv with `astral-sh/setup-uv` v5.4.2 and does not pin a uv version.
- **`uv.lock`** exists at the root locally, but `.gitignore` lists it and git does not track it. CI resolves dependencies fresh on every run, so its versions cannot be read from the repository.
- **hatchling** is the build backend of both packages. Their wheels contain only `src/fmql` or `src/fmql_semantic`.
- **Versions**:
  - Each package's version is a static `version` in its own `pyproject.toml`.
  - At runtime, `__version__` is read through `importlib.metadata` (`packages/fmql/src/fmql/__init__.py`, `packages/fmql-semantic/src/fmql_semantic/__init__.py`).
  - The two packages are versioned independently (`docs/monorepo.md`).
- **make**: the root `Makefile` has the targets `help`, `format`, `lint`, `test` and `cov`. Each runs its tool through `uv run`.
- **Release** (`.github/workflows/publish-core.yml`, `.github/workflows/publish-semantic.yml`):
  - Pushing a tag `core-v<version>` publishes `fmql`, and `semantic-v<version>` publishes `fmql-semantic`.
  - The workflow first checks that the tag's version equals the package's `pyproject.toml` version.
  - It then builds with `python -m build` on Python 3.11 and publishes to PyPI with `pypa/gh-action-pypi-publish`, using OIDC trusted publishing in the GitHub environment `pypi`.
- **Leftovers on disk, not tracked and not used by any command**:
  - `dist/` holds old artifacts (`fmql-0.2.2`, `fmql_semantic-0.1.1`).
  - `UNKNOWN.egg-info/` at the root comes from a setuptools build of the root `pyproject.toml`, which has no `[project]`.
  - Both are gitignored.

## Commands

All commands run from the repository root unless a `cd` is shown.

### Set up

```bash
uv sync                 # both packages (editable) + dev group into .venv/
uv sync --group dev     # what CI runs; same result
```

`packages/fmql/README.md` (and the root `README.md`, a symlink to it) offers `pip install -e '.[dev]'` as an alternative. That does not match the manifests: the root has no `[project]` and there is no `dev` extra, because `dev` is a uv dependency group.

### Run

```bash
uv run fmql --help
uv run fmql version                       # prints 0.3.0
uv run fmql <command> --help
uv run fmql query 'MATCH (a)-[:mentions]->(b) RETURN a, b' -w examples/vault_1
uv run fmql list-backends                 # grep, plus semantic when fmql-semantic is installed
```

Every workspace command takes `--workspace/-w ROOT` and defaults to the current directory. The library is imported as `from fmql import Workspace, Query`.

`fmql-semantic` has no CLI of its own. It is used through `fmql index --backend semantic` and `fmql search --backend semantic`, and it needs `FMQL_EMBEDDING_MODEL` and provider credentials to talk to a real provider.

### Build

The project builds its distributions only in CI, per package:

```bash
cd packages/fmql && python -m build --outdir ../../dist
cd packages/fmql-semantic && python -m build --outdir ../../dist
```

The `build` package is not in the `dev` group; CI installs it with `python -m pip install --upgrade build`. The installed uv also supports `uv build --package fmql` and `uv build --package fmql-semantic`, but no project file uses them.

### Test

Test command: make test

- `make test` runs `cd packages/fmql && uv run pytest`, then `cd packages/fmql-semantic && uv run pytest`.
- Each package's `pyproject.toml` sets `testpaths = ["tests"]` and `addopts = "-q"`.
- Make stops at the first failing package, so a failure in `fmql` keeps the `fmql-semantic` suite from running.
- `CLAUDE.md` names `make format`, `make lint` and `make test` as the commands to run after a change.

Related commands:

- `make cov` runs only the `fmql` suite, with coverage (`--cov=fmql --cov-report=term-missing --cov-report=xml --cov-fail-under=84`).
- CI (`.github/workflows/ci.yml`) runs on pushes to `main` and on pull requests. It has one job per package (a matrix), and each job:
  - runs lint on that package's `src` and `tests`;
  - runs `uv run pytest --cov=<import_name> --cov-report=term-missing --cov-report=xml:coverage.xml --cov-fail-under=<n>` in the package's directory, with `n` = 84 for `fmql` and 0 for `fmql-semantic`;
  - uploads `coverage.xml`.
- To run one test, for example: `cd packages/fmql && uv run pytest tests/test_cypher.py -k <name>`.

Test-environment facts:

- `packages/fmql-semantic/tests/conftest.py` skips the whole `fmql-semantic` suite when sqlite-vec cannot be imported or its extension cannot be loaded.
- That conftest replaces `litellm.aembedding` and `litellm.arerank` with fakes from `packages/fmql-semantic/tests/fakes/`, so the suite needs no network and no API keys.
- `packages/fmql/tests/conftest.py` resets the search-backend registry cache around every test.

## Quick checks

Format check: uv run black --check packages/fmql/src packages/fmql/tests packages/fmql-semantic/src packages/fmql-semantic/tests

Lint: make lint

- **black** (line length 100, target `py311`, configured in the root `pyproject.toml`) is the formatter.
  - `make format` runs `uv run black` on the same four paths and rewrites files.
  - The format-check line above is the check-only form; `make lint` runs that same command as its second step.
- **`make lint`** runs `uv run ruff check` and then `uv run black --check`, over `packages/fmql/src`, `packages/fmql/tests`, `packages/fmql-semantic/src` and `packages/fmql-semantic/tests`.
  - ruff uses line length 100, target `py311` and rule sets `E`, `F`, `W` and `I` (import sorting, with `fmql` and `fmql_semantic` as first-party).
  - No target runs `ruff format` or `ruff check --fix`.
  - Files outside those four paths (`examples/`, `docs/`, the workflows) are not checked.
- On 2026-12-15, both checks passed with the local `.venv` tools: black left 141 files unchanged and ruff reported "All checks passed!".

## Wanda IDE settings in `WORKSPACE.md`

At this onboarding, `WORKSPACE.md` had no `test_command` and no `checks`. They were set from what is above: `test_command: 'make test'`, and `checks` with the black check first and `make lint` second.

## What could not be determined

- **CI's dependency versions**: `uv.lock` is not committed and CI does not pin the uv version.
- **Python 3.12 and 3.13**: the classifiers list them, but no workflow tests them.
- **Top-level README**: `docs/monorepo.md` describes a top-level `README.md` that gives a monorepo overview. In practice, the root `README.md` is a symlink to `packages/fmql/README.md`.
