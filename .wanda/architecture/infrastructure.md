# Infrastructure

FMQL has no hosted deployment. It is two Python packages, `fmql` and `fmql-semantic`, built by GitHub Actions and published to PyPI. They run on their users' machines as a CLI (`fmql`) or as an imported library. There is no server, database, staging environment or cloud account in the repository.

The infrastructure in the repository is:

- three GitHub Actions workflows in `.github/workflows/`:
  - `ci.yml`, for lint and tests;
  - `publish-core.yml` and `publish-semantic.yml`, which publish to PyPI when a tag is pushed;
- the root `Makefile`;
- the uv workspace configuration in the root `pyproject.toml`.

The repository has none of these:

- Dockerfiles or compose files;
- Terraform, Helm or Kubernetes manifests;
- Procfiles, serverless config or deploy scripts;
- sample environment files (`.env.example` or similar);
- pre-commit config, Dependabot or Renovate config, or CODEOWNERS.

The GitHub repository is `github.com/buyuk-dev/fmql`. This is the `origin` remote, and both packages' `[project.urls]` point to it.

## Where the system runs

### Users' machines (the production environment)

The released packages run wherever a user installs them, with Python ≥ 3.11. Both packages' classifiers say "OS Independent" and list Python 3.11, 3.12 and 3.13. Only Python 3.11 on Linux (CI) and macOS (development) are ever exercised; see `stack.md`.

- **Install commands**, as the READMEs (`packages/fmql/README.md`, `packages/fmql-semantic/README.md`) give them:
  ```bash
  pip install fmql
  pip install fmql-semantic          # pulls fmql>=0.3.0 from PyPI
  pipx install fmql
  pipx inject fmql fmql-semantic     # a plugin must live in fmql's own environment
  ```
- **The plugin system at install time:**
  - A search backend is a separate distribution that declares an entry point in the group `fmql.search_index`.
  - Installing it into the same Python environment as `fmql` is the only registration step. No config file is involved.
  - This is why the READMEs say `pipx inject` and not `pipx install`.
  - `fmql` itself registers `grep`, and `fmql-semantic` registers `semantic`. Third-party backends are built the same way, outside this repository (`packages/fmql/README.md`, "Writing a search backend").
- **What is written on a user's machine:**
  - edited `.md` files, each through a sibling `<file>.tmp`;
  - the semantic index, by default `<workspace>/.fmql/semantic.db`, plus its `-wal`/`-shm` files.
- **Network use at run time.** The core package makes no network calls. `fmql-semantic` calls the embedding and rerank provider that the user's model string names, through LiteLLM. This can be a remote API or a local server such as Ollama. See "Outside services".
- **Agent skill files** (`packages/fmql/skills/fmql/SKILL.md`, `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`):
  - They are not in the wheels, which hold only `src/fmql` and `src/fmql_semantic`.
  - Hatchling's default sdist includes them. The old sdists in the local `dist/` folder (`fmql-0.2.2.tar.gz`, `fmql_semantic-0.1.1.tar.gz`) contain `skills/…/SKILL.md`, and also `tests/`, `CHANGELOG.md` and, for core, `docs/hero.gif`.
  - No document says how users are meant to install the skills.

### PyPI (where releases live)

- PyPI hosts the projects `fmql` (pypi.org/project/fmql) and `fmql-semantic` (pypi.org/project/fmql-semantic).
- Each package's `README.md` is its PyPI description (`readme = "README.md"` in its `pyproject.toml`).
- The core README shows images from other hosts:
  - `https://raw.githubusercontent.com/buyuk-dev/fmql/main/packages/fmql/docs/hero.gif`, which is the file on GitHub's `main` branch, not a copy in the package;
  - badges from `img.shields.io`;
  - the CI badge `https://github.com/buyuk-dev/fmql/actions/workflows/ci.yml/badge.svg`.
- `fmql-semantic`'s published metadata depends on `fmql>=0.3.0` from PyPI. The workspace link `[tool.uv.sources] fmql = { workspace = true }` in `packages/fmql-semantic/pyproject.toml` is read only by uv, so it is not in the built package.

### GitHub (source, CI, publishing)

- **Runners.** The workflows run on GitHub-hosted `ubuntu-latest` runners.
- **Coverage.** Coverage reports are kept as workflow artifacts. No coverage service is used.
- **Publishing.** Publishing uses the GitHub environment `pypi`, shared by both publish workflows. It uses GitHub's OIDC token for PyPI trusted publishing.
- **Labels.** Issues are labelled by package (`package:core`, `package:semantic`), according to `docs/monorepo.md`.
- **Settings outside the repository.** These are configured on GitHub, so the repository does not show them:
  - branch protection;
  - tag rulesets;
  - the `pypi` environment's protection rules.

### A developer's machine

- **The machine.** This clone is on macOS. It uses uv 0.7.2, and `.venv/` holds CPython 3.11.15 from Homebrew's `python@3.11`. `.python-version` pins `3.11`.
- **Setup and the everyday commands**, all run from the repository root (see `stack.md`):
  ```bash
  uv sync              # both packages editable + the dev group into .venv/
  make format          # uv run black <the four src/tests paths>
  make lint            # uv run ruff check …, then uv run black --check …
  make test            # cd packages/fmql && uv run pytest; then the same in packages/fmql-semantic
  make cov             # fmql only, coverage, fails under 84%
  uv run fmql --help
  ```
- **Lock file.** `uv.lock` exists locally but is gitignored, so every machine resolves its own versions.
- **Packages for `uv sync`** come from pypi.org. No other index is configured: there is no `[[tool.uv.index]]` and no `index-url` anywhere.
- **Running `fmql-semantic` for real** needs a model and provider credentials. The developer supplies them from their own shell or dotenv file; the repository has no dotenv file and no sample of one.
  - Running `uv run fmql index --backend semantic -w .` here would write `./.fmql/semantic.db` at the repository root.
  - `.gitignore` does not list `.fmql/`.
- **Local files from commands**, all gitignored:
  - `.coverage` and `coverage.xml` from `make cov`;
  - `.pytest_cache/` and `.ruff_cache/`;
  - `*.log` and `*.cyjs`, from manual runs;
  - `dist/` and `UNKNOWN.egg-info/`, old build leftovers (see `stack.md`).
- **Wanda IDE** keeps its state in `.wanda/`, which is untracked.

### A browser (the graph viewer)

`examples/viewer.html` is opened straight from disk in a browser. It loads its JavaScript from the jsDelivr CDN at run time (see "Outside services"), so it does not work offline. It is not packaged or deployed anywhere.

## How it is deployed

A release is a publication of one package to PyPI, started by pushing a tag. Each package is released on its own, with its own version and tag prefix (`docs/monorepo.md`):

| Package | Version source | Tag | Workflow |
|---|---|---|---|
| `fmql` | `version` in `packages/fmql/pyproject.toml` | `core-v<version>` | `.github/workflows/publish-core.yml` ("Publish core") |
| `fmql-semantic` | `version` in `packages/fmql-semantic/pyproject.toml` | `semantic-v<version>` | `.github/workflows/publish-semantic.yml` ("Publish semantic") |

The version is written in one place only: at run time, `__version__` is read from package metadata.

### Steps

What the git history shows of past releases:

1. **By hand: prepare the release.** On a branch:
   - bump `version` in `packages/<pkg>/pyproject.toml`;
   - add a `## [x.y.z] - YYYY-MM-DD` entry to `packages/<pkg>/CHANGELOG.md`.

   For 0.3.0 this was branch `feature/release-0.3.0`, merged to `main` as PR #16 (commit `0d80fb2`, "Release fmql 0.3.0 (#16)"). That commit touched only the CHANGELOG and the `pyproject.toml`. An earlier release, #12 (fmql 0.2.2 and fmql-semantic 0.1.1), combined the version bumps with code changes.
2. **On GitHub: merge to `main`.** Opening and updating the pull request runs CI (see below).
3. **By hand: create and push the tag**, from a developer's machine. No workflow creates tags. `core-v0.3.0` is an annotated tag with the message `fmql 0.3.0`, which matches:
   ```bash
   git tag -a core-v0.3.0 -m "fmql 0.3.0"
   git push origin core-v0.3.0
   ```
   The earlier tags checked (`semantic-v0.1.2`, `v0.1.0`) are lightweight. The workflows react to the tag name alone, so either kind works. When both packages are released from one commit, that commit gets both tags (`core-v0.2.2` and `semantic-v0.1.1` are on `6997a2b`).
4. **Automatic: the publish workflow runs.** It has three jobs: verify, build, publish (see "Publish core / Publish semantic" below). It runs no lint and no tests, and it does not check that the tagged commit is on `main` or that CI passed on it.
5. **Nothing follows.** The workflows create no GitHub Release, do not touch the CHANGELOG and open no next version.

The old `v0.1.0` tag predates the monorepo. No current workflow reacts to `v*` tags; `docs/monorepo.md` calls them historical.

### Release state seen in this clone (2026-12-15)

These facts come from this clone's tags and remote-tracking refs. No fetch was run, and neither GitHub nor PyPI was queried.

- **Tags, in order:**
  - `v0.1.0`
  - `core-v0.2.0`
  - `semantic-v0.1.0`
  - `core-v0.2.1`
  - `core-v0.2.2` and `semantic-v0.1.1` (same commit)
  - `core-v0.2.3` and `semantic-v0.1.2` (same commit)
  - `core-v0.3.0`
- **`fmql`:**
  - `packages/fmql/pyproject.toml` says `0.3.0`, the last tagged version.
  - `main` has many commits after `core-v0.3.0` (wikilinks, markdown links, directory links, diagnostics, the fast YAML path, workspace-relative paths).
  - `packages/fmql/CHANGELOG.md` has no entry for any of them, and no "Unreleased" section.
- **`fmql-semantic`:**
  - `packages/fmql-semantic/pyproject.toml` says `0.1.3`, and `CHANGELOG.md` has a `[0.1.3] - 2026-05-18` entry (the switch to apsw).
  - There is no `semantic-v0.1.3` tag, and the commit that bumps the version (`399ff72`) is not on any remote branch.
  - As far as this clone shows, 0.1.3 has not been published.
- **Local `main`** is 19 commits ahead of `origin/main`, which is at `89ff1e0`.

## What CI runs

GitHub Actions runs every workflow; there is no other CI system. Every third-party action is pinned to a commit SHA, with its version in a comment. The workflows reference no `secrets.*`.

### CI (`.github/workflows/ci.yml`)

- **Starts on:**
  - a `push` to `main`;
  - any `pull_request`, with the default activity types (opened, synchronize, reopened).

  It does not run on pushes to other branches, unless they have a pull request; on tags; on a schedule; or by hand (there is no `workflow_dispatch`).
- **Job:** `test`, shown as `test (fmql)` and `test (fmql-semantic)`.
  - It runs on `ubuntu-latest`, with a matrix of two entries and `fail-fast: false`:

    | `package` | `import_name` | `cov_threshold` |
    |---|---|---|
    | `fmql` | `fmql` | `"84"` |
    | `fmql-semantic` | `fmql_semantic` | `"0"` |
  - It sets no `permissions` block, so the job token has the repository's default permissions.
- **Steps, for each package:**
  1. `actions/checkout` v4.3.1.
  2. `astral-sh/setup-uv` v5.4.2, with `python-version: "3.11"` and `enable-cache: true` (the GitHub Actions cache).
     - No uv version is pinned.
     - Which interpreter uv then uses (one on the runner image, or one uv downloads) is not visible in the repository.
     - setup-uv's default cache key is built from `uv.lock`, which is not committed, so what the cache holds between runs could not be told.
  3. `uv sync --group dev`. This installs both workspace packages and the dev group, resolving versions fresh on every run, since there is no lock file and no `--locked` or `--frozen`.
  4. Lint, run from the repository root:
     ```bash
     uv run ruff check packages/${{ matrix.package }}/src packages/${{ matrix.package }}/tests
     uv run black --check packages/${{ matrix.package }}/src packages/${{ matrix.package }}/tests
     ```
  5. Tests with coverage, run in `packages/${{ matrix.package }}`:
     ```bash
     uv run pytest \
       --cov=${{ matrix.import_name }} \
       --cov-report=term-missing \
       --cov-report=xml:coverage.xml \
       --cov-fail-under=${{ matrix.cov_threshold }}
     ```
  6. `actions/upload-artifact` v4.6.2, with `if: always()`. It uploads `packages/<package>/coverage.xml` as the artifact `coverage-fmql` or `coverage-fmql-semantic`.
- **How CI differs from the local `make` targets:**
  - CI does not call `make`.
  - **Lint.** Each CI job lints only its own package's two paths. `make lint` lints all four.
  - **Coverage.** `make test` runs no coverage. `make cov` matches CI's `fmql` test step but covers only `fmql`. CI also checks `fmql-semantic` coverage, but with a threshold of 0.
  - **Tool versions.** CI's tool versions (ruff, black, pytest) are resolved fresh, so they can differ from the local `.venv`.
  - **What CI never does:** build the distributions before a tag is pushed, or run on any Python other than 3.11 or any OS other than Ubuntu.
- **The `fmql-semantic` job** tests against the workspace copy of `fmql`, not a published one. Its suite is skipped whole if sqlite-vec cannot be loaded (`packages/fmql-semantic/tests/conftest.py`).

### Publish core / Publish semantic (`.github/workflows/publish-core.yml`, `.github/workflows/publish-semantic.yml`)

The two files are the same except for the tag prefix and the package directory.

- **Starts on:** a `push` of a tag matching `core-v*` (core) or `semantic-v*` (semantic). There is no `workflow_dispatch`; a failed run can only be re-run from the GitHub UI.
- **Job `verify`** (`ubuntu-latest`):
  1. Checks out the repository.
  2. Takes the version from `GITHUB_REF_NAME` with the prefix removed. It reads the first `version = "…"` line of `packages/fmql/pyproject.toml` (or `packages/fmql-semantic/pyproject.toml`), using `grep -E '^version\s*=\s*"' … | head -1 | sed …`.
  3. Fails with `::error::Tag version (…) does not match … version (…)` when the two differ.
  4. Writes `version` to the job outputs. No later job reads it.
- **Job `build`** (needs `verify`, `ubuntu-latest`):
  1. `actions/checkout` v4.3.1.
  2. `actions/setup-python` v5.6.0, with `python-version: "3.11"`. uv is not used here.
  3. `python -m pip install --upgrade build`.
  4. In `packages/fmql` (or `packages/fmql-semantic`): `python -m build --outdir ../../dist`. This builds an sdist and a wheel with hatchling, which build fetches from PyPI into an isolated environment.
  5. `actions/upload-artifact` v4.6.2 uploads `dist/` as the artifact `dist`.
- **Job `publish`** (needs `build`, `ubuntu-latest`):
  - It runs in `environment: pypi`, with `permissions: id-token: write`.
  - Steps:
    1. `actions/download-artifact` v4.3.0 downloads `dist` into `dist/`.
    2. `pypa/gh-action-pypi-publish` v1.14.0 runs with no inputs. It therefore uploads to the default repository (PyPI, not TestPyPI) using trusted publishing (OIDC). No API token is involved.

## Outside services

### PyPI

- **Used for:**
  - the release target for both packages;
  - the source of every dependency: `uv sync` locally and in CI, `pip install build` and hatchling in the publish build.
- **In development:** the real pypi.org, reached by uv's default index.
- **In tests:** not used; the tests install nothing.
- **Publishing:** only from the publish workflows, through trusted publishing. The trusted-publisher setup on PyPI's side cannot be seen from the repository.

### GitHub

- **Used for:**
  - source hosting;
  - Actions runners, the Actions cache (setup-uv) and workflow artifacts;
  - the `pypi` environment and the OIDC tokens used to publish;
  - issues;
  - the README's hero image and CI badge.
- **In development:** reached with git over SSH (`git@github.com:buyuk-dev/fmql.git`).
- **Third-party actions** come from GitHub: `actions/checkout`, `astral-sh/setup-uv`, `actions/setup-python`, `actions/upload-artifact`, `actions/download-artifact` and `pypa/gh-action-pypi-publish`, all pinned by SHA.

### Embedding providers, through LiteLLM (`fmql-semantic` only)

- **Used for:** turning packet text into vectors.
  - Every `fmql index --backend semantic` makes one probe call, then batched `litellm.aembedding` calls.
  - Hybrid and dense `fmql search --backend semantic` embeds the query the same way.
- **Which provider** follows from the model string (`FMQL_EMBEDDING_MODEL` or `--option model=`). `packages/fmql-semantic/README.md` names:
  - OpenAI (`openai/text-embedding-3-small`, `openai/text-embedding-3-large`);
  - Voyage (`voyage/voyage-3`);
  - Ollama (`ollama/nomic-embed-text`), at `OLLAMA_API_BASE` or `--option api_base=http://localhost:11434`.
- **Credentials:**
  - `FMQL_EMBEDDING_API_KEY` and `FMQL_EMBEDDING_API_BASE`;
  - or the provider's own variables, which LiteLLM reads (`OPENAI_API_KEY`, `VOYAGE_API_KEY`, `AZURE_API_*`, `OLLAMA_API_BASE`, …);
  - or a dotenv file passed with `--option env=PATH`, whose keys are copied into `os.environ` without overriding existing ones.
- **In development:** whatever account or local server the developer configures. Nothing in the repository names one.
- **In tests:** never reached. An autouse fixture in `packages/fmql-semantic/tests/conftest.py` replaces `litellm.aembedding` with `fake_aembedding` from `packages/fmql-semantic/tests/fakes/provider.py`, which returns deterministic 8-dimension vectors built from hashes. `FailingEmbedder` stands in for provider errors.

### Rerank providers, through LiteLLM (`fmql-semantic` only, optional)

- **Used for:** reordering search candidates when `FMQL_RERANKER_MODEL` or `--option reranker_model=` is set, through `litellm.arerank`.
  - It reuses the embedding `api_base`/`api_key`.
  - A failure falls back to RRF order, unless `rerank_required` is set.
- **Providers** named in the README: Cohere (`cohere/rerank-v3.5`, with `COHERE_API_KEY`) and Voyage.
- **In development:** as for embeddings.
- **In tests:** `litellm.arerank` is replaced by `fake_arerank` in the same fixture, and `FailingReranker` stands in for provider errors.

### LiteLLM's model price map (`raw.githubusercontent.com`)

- **Used for:** nothing in FMQL's own code. LiteLLM fetches this file itself when it is first imported.
  - In the installed LiteLLM 1.83.0 (`litellm/__init__.py`, `litellm/litellm_core_utils/get_model_cost_map.py`), importing `litellm` makes an HTTP GET for `https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json` with a 5-second timeout.
  - On any failure it falls back to a copy bundled with LiteLLM.
  - Setting `LITELLM_LOCAL_MODEL_COST_MAP=True` skips the fetch. Nothing in the repository sets it.
- **When it is imported:**
  - At run time, `fmql_semantic` imports `litellm` lazily, on the first embed or rerank.
  - In tests, the autouse fixture imports it before every `fmql-semantic` test, so the suite tries this one request per process.
  - Without network the request fails and the bundled copy is used.
- CI resolves LiteLLM fresh, so its behaviour there could differ from 1.83.0.

### jsDelivr CDN (the viewer only)

- **Used for:** the scripts `examples/viewer.html` loads:
  - `cytoscape@3.30.2`;
  - `layout-base@2.0.1`;
  - `cose-base@2.2.0`;
  - `cytoscape-fcose@2.2.0`;
  - `cytoscape-cose-bilkent@4.1.0`.

  All come from `https://cdn.jsdelivr.net/npm/…`.
- **In development:** loaded live by the browser.
- **In tests:** none; the viewer has no tests.

### Not outside services

These run in-process:

- SQLite, which apsw bundles;
- sqlite-vec, whose wheel ships the extension;
- PyYAML/libyaml;
- ruamel.yaml.

The core package has no outside service at all.

## Environment variables and secrets

Names only.

- **CI and publishing:**
  - The workflows read only GitHub's built-in `GITHUB_REF_NAME` and `GITHUB_OUTPUT`.
  - They reference no repository or environment secret: publishing uses the OIDC token (`id-token: write`).
- **`fmql` at run time:** `FMQL_DEBUG`, which shows tracebacks on `fmql index` and `fmql search` only.
- **`fmql-semantic` at run time:**
  - `FMQL_EMBEDDING_MODEL`, `FMQL_EMBEDDING_API_BASE`, `FMQL_EMBEDDING_API_KEY`, `FMQL_EMBEDDING_BATCH_SIZE`, `FMQL_EMBEDDING_CONCURRENCY`, `FMQL_EMBEDDING_MAX_TOKENS`, `FMQL_RERANKER_MODEL` and `FMQL_RERANKER_TOP_N`.
  - The provider variables LiteLLM reads.
  - `LITELLM_LOCAL_MODEL_COST_MAP` and `LITELLM_MODEL_COST_MAP_URL`, which LiteLLM reads and the project never sets.
- **In the `fmql-semantic` tests:** the `embed_model_env` fixture sets `FMQL_EMBEDDING_MODEL=fake/embed` with `monkeypatch`.
- **No env file is committed.** `.gitignore` does not list `.env`.

## What could not be determined

- **GitHub settings.** These are configured on GitHub, and the repository does not show them:
  - whether the `pypi` environment needs a reviewer's approval;
  - branch protection on `main`, and whether CI must pass before a merge;
  - tag rulesets, which `docs/monorepo.md` step 5 says should match the `core-v*`/`semantic-v*` convention;
  - the default workflow token permissions;
  - artifact retention.
- **PyPI.** Not queried. So these are unknown:
  - which versions are actually published, including whether `fmql-semantic` 0.1.3 was uploaded some other way;
  - how the trusted publishers are configured.
- **Who pushes release tags, and from where.** The tagger on `core-v0.3.0` is the maintainer, so the tag was made on a developer's machine. No document describes the release steps above; they are pieced together from the workflows, the release commits and `docs/monorepo.md`.
- **Whether a release was ever uploaded from a developer's machine.** The local `dist/` holds `fmql-0.2.2` and `fmql_semantic-0.1.1` artifacts, laid out as `python -m build --outdir ../../dist` would leave them. Whether they were built only to check, or also uploaded, cannot be told.
- **CI's real environment:**
  - the uv version;
  - where the Python 3.11 comes from;
  - the resolved dependency versions;
  - how the setup-uv cache behaves without a committed `uv.lock`.

  No CI logs were read.
- **Whether CI passes on the current local `main`.** Those 19 commits have not been pushed, so CI has not seen them.
- **Real provider behaviour.** Nothing in the repository calls a real embedding or rerank provider, so the shapes of real LiteLLM responses are trusted, not checked. `architecture.md` notes the same.
