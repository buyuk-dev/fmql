# Supervision

This file lists the parts of FMQL that an agent cannot build or verify alone: what each part is, why it needs a person, what that person does, and how it is done now. An agent works in a copy of the repository with a shell. It can run everything the repository and this machine hold:

- `make format`, `make lint` and `make test` (both suites need no network, service or credential; see `tests.md`);
- every `fmql` command, through `uv run fmql …`;
- the graph viewer, in a headless browser.

The parts below are what remains. Facts about this machine were checked on 2026-12-15.

| Part | Kind | Why a person is needed |
|---|---|---|
| Releasing `fmql` or `fmql-semantic` to PyPI | Deploys to production | A pushed tag publishes to the real PyPI, which never takes a version twice |
| Pushing to `main` on GitHub | Deploys to production | `main` serves the hero GIF shown on the PyPI page |
| Embedding and rerank providers (`fmql-semantic` run for real) | Credentials and outside accounts | Needs a provider key or a local embedding model; neither is in the repository |
| GitHub: pull requests, CI results, settings | Credentials and outside accounts | Lives on github.com and is done in the repository owner's name |
| PyPI: the projects and their trusted publishers | Credentials and outside accounts | Lives on pypi.org; the shell holds no PyPI credential |
| The graph viewer, `examples/viewer.html` | Judging how something looks | No tests or baseline; layouts are random; whether it reads well is a judgment |
| The README visuals and the hero GIF | Judging how something looks | Recorded by hand from a live terminal session; no script for it |
| The CLI in a real terminal | Judging how something looks | Some output appears only in a terminal |

## Deploys to production

FMQL has no server and no hosted deployment (`infrastructure.md`). Its production is PyPI: users install `fmql` and `fmql-semantic` from there and run them on their own machines.

### Releasing a package to PyPI

- **What it is.**
  - Workflows:
    - `.github/workflows/publish-core.yml` starts on a pushed tag `core-v<version>` and publishes `fmql`;
    - `.github/workflows/publish-semantic.yml` starts on `semantic-v<version>` and publishes `fmql-semantic`.
  - Each workflow has three jobs:
    1. `verify` checks that the tag's version equals `version` in `packages/fmql/pyproject.toml` or `packages/fmql-semantic/pyproject.toml`;
    2. `build` runs `python -m build --outdir ../../dist` in the package folder;
    3. `publish` runs `pypa/gh-action-pypi-publish` in the GitHub environment `pypi`, with OIDC trusted publishing.
  - Inputs a person prepares in the repository:
    - the `version` in `packages/<pkg>/pyproject.toml`;
    - a `## [x.y.z] - YYYY-MM-DD` entry in `packages/<pkg>/CHANGELOG.md`.
- **Why an agent cannot do it alone.**
  - **It cannot be undone.** Pushing a tag to `origin` (`git@github.com:buyuk-dev/fmql.git`) publishes to the real PyPI, not TestPyPI. PyPI never accepts the same version twice, so a bad upload can only be yanked and followed by a new version.
  - **The workflow checks almost nothing.** It runs no lint and no tests. It does not check that the tagged commit is on `main` or that CI passed on it. The tag-name check is the only guard.
  - **The steps run outside the copy.** The build and upload run on GitHub's runners. The trusted-publisher link is configured on pypi.org. Whether the `pypi` environment asks for a reviewer's approval is set on GitHub and cannot be seen from the repository.
  - **The shell acts as the maintainer.** On this machine, git reaches GitHub over SSH and `gh` is logged in as the repository owner's account. A tag pushed from this shell is published in the maintainer's name.
  - **The result can only be checked off the machine,** on the Actions run page and on `pypi.org/project/fmql` and `pypi.org/project/fmql-semantic`.
- **What a person does.**
  - Decides that a package is released, and at which version.
  - Merges the release branch into `main` on GitHub.
  - Creates and pushes the tag.
  - Watches the publish run, approves the `pypi` environment if it asks, and re-runs a failed run from the GitHub UI (there is no `workflow_dispatch`).
  - Checks the published page and installs the release.
  - An agent can prepare the version bump and the CHANGELOG entry on a branch. The steps above stay with the person.
- **How it is done now.** By hand, from the maintainer's machine. Release 0.3.0 went this way:
  1. The bump and the CHANGELOG entry were made on a branch, `feature/release-0.3.0`.
  2. It was merged as a pull request ("Release fmql 0.3.0 (#16)").
  3. The tag was created and pushed:
     ```bash
     git tag -a core-v0.3.0 -m "fmql 0.3.0"
     git push origin core-v0.3.0
     ```

  No script, Makefile target or document holds these steps. No GitHub Release is created afterwards.
- **State in this clone.**
  - `fmql` is at `0.3.0`, the last tag, with unreleased commits on `main` and no CHANGELOG entry for them.
  - `fmql-semantic` is bumped to `0.1.3`, with a CHANGELOG entry, but has no `semantic-v0.1.3` tag.
  - Local `main` is 19 commits ahead of `origin/main`.

### Pushing to `main` on GitHub

- **What it is.** The `main` branch of `github.com/buyuk-dev/fmql`.
- **Why it reaches production.**
  - The PyPI description of `fmql` is `packages/fmql/README.md`. That README shows its hero image from `https://raw.githubusercontent.com/buyuk-dev/fmql/main/packages/fmql/docs/hero.gif`.
  - It also shows the CI badge for `main`, `https://github.com/buyuk-dev/fmql/actions/workflows/ci.yml/badge.svg`.
  - So changing or removing `packages/fmql/docs/hero.gif` on `main`, or breaking CI on `main`, changes the published PyPI page with no release.
- **What a person does.** Merges pull requests into `main` and pushes it. Changes are made on `feature/<feature-name>` branches (`CLAUDE.md`).
- **How it is done now.** By hand, with git over SSH and pull requests on GitHub.

## Credentials and outside accounts

### Embedding and rerank providers: running `fmql-semantic` for real

- **What it is.**
  - Code:
    - `packages/fmql-semantic/src/fmql_semantic/embeddings.py` calls `litellm.aembedding`;
    - `packages/fmql-semantic/src/fmql_semantic/reranker.py` calls `litellm.arerank`;
    - configuration is read by `packages/fmql-semantic/src/fmql_semantic/config.py` and `dotenv.py`.
  - Commands:
    ```bash
    uv run fmql index --backend semantic -w <workspace> --option model=<litellm-model>
    uv run fmql search "<text>" --backend semantic -w <workspace>
    ```
  - Settings, names only:
    - `FMQL_EMBEDDING_MODEL`, `FMQL_EMBEDDING_API_KEY` and `FMQL_EMBEDDING_API_BASE`;
    - `FMQL_RERANKER_MODEL`;
    - or the provider's own variables (`OPENAI_API_KEY`, `VOYAGE_API_KEY`, `COHERE_API_KEY`, `AZURE_API_*`, `OLLAMA_API_BASE`);
    - or a dotenv file passed with `--option env=PATH`.
  - Providers named in `packages/fmql-semantic/README.md`: OpenAI, Voyage and Ollama for embeddings; Cohere and Voyage for rerank.
- **Why an agent cannot do it alone.**
  - **`fmql index --backend semantic` needs an embedding model.** Every build makes a probe call to the model before it opens the index file. Only `search` can skip embeddings, with `--option sparse_only=true`, and it needs an index that was already built.
  - **The repository holds no credential.** It has no key, no dotenv file and no sample of one.
  - **This machine holds none in the shell either.** On 2026-12-15, no `FMQL_*`, provider key or `LITELLM_*` variable was set.
  - **The local route has no model.** An Ollama server answers on `localhost:11434`, but it holds only two generative models (`gemma4`, `jedi-7b`) and none of the embedding models the README names. Pulling one downloads it from Ollama's registry. Whether the two installed models return embeddings through LiteLLM was not tried.
  - **The tests never reach a provider.** `packages/fmql-semantic/tests/conftest.py` replaces `litellm.aembedding` and `litellm.arerank` with fakes from `packages/fmql-semantic/tests/fakes/`. So these are never checked:
    - the shape of real LiteLLM responses;
    - the `api_base`/`api_key` plumbing;
    - rerank against a real model;
    - retrieval quality (there are no evals; `tests.md`).
  - **Remote providers cost money,** billed to the account whose key is used.
  - **It writes into the repository.** `-w .` at the repository root would write `.fmql/semantic.db`, which `.gitignore` does not list.
- **What a person does.**
  - Supplies the model string and the key, in their own shell or in a dotenv file passed with `--option env=PATH`; or runs a local Ollama with an embedding model.
  - Runs `fmql index` and `fmql search` on a workspace.
  - Judges whether the hits are relevant, and pays for the calls.
- **How it is done now.** By hand, from the maintainer's shell. Nothing in the repository records a real run. The hero GIF shows one (`fmql search … --backend semantic`).

### GitHub: pull requests, CI results and repository settings

- **What it is.**
  - The repository `github.com/buyuk-dev/fmql`, and `.github/workflows/ci.yml`.
  - CI runs one job per package on `ubuntu-latest`, on every push to `main` and every pull request, resolving dependencies fresh because `uv.lock` is not committed.
  - Settings that live only on GitHub: branch protection on `main`, tag rulesets, the `pypi` environment's rules, workflow token permissions, and the issue labels `package:core` and `package:semantic`.
- **Why an agent cannot do it alone.**
  - **CI's verdict is on GitHub.** CI runs on GitHub's runners, with dependency versions that can differ from the local `.venv`. An agent can run the same commands locally (`make lint`, `make test`, `make cov`), but the verdict on a branch exists only on GitHub.
  - **The settings are invisible from the copy.**
  - **Acting there is public.** This machine's `gh` and git are logged in as the repository owner's account, so a pushed branch, a pull request or a comment is made public in the owner's name.
- **What a person does.**
  - Pushes branches and opens and merges pull requests.
  - Reads CI results and re-runs failed jobs.
  - Changes repository settings, and files and labels issues.
- **How it is done now.** By hand: git over SSH from the maintainer's machine, and the GitHub web console.

### PyPI: the projects and their trusted publishers

- **What it is.**
  - The PyPI projects `fmql` and `fmql-semantic`.
  - Their trusted-publisher entries, which let the publish workflows upload through GitHub's OIDC token with no API token.
- **Why an agent cannot do it alone.**
  - The account and its settings are on pypi.org.
  - The shell holds no PyPI credential: there is no `~/.pypirc` and no `twine`, and the workflows reference no secret.
  - Which versions are actually published can be learned only from pypi.org.
- **What a person does.**
  - Owns the projects and keeps the trusted-publisher entries pointing at the two workflows and the `pypi` environment.
  - Yanks a bad release.
- **How it is done now.** From the pypi.org web console. The local `dist/` holds old artifacts (`fmql-0.2.2`, `fmql_semantic-0.1.1`); whether anything was ever uploaded from this machine is unknown (`infrastructure.md`).

## Hardware

The project has no hardware part.

- FMQL is pure Python. apsw's wheel bundles SQLite, and sqlite-vec's wheel ships its extension. There is no device, sensor or GPU.
- The one platform out of reach is Windows. This machine is macOS and CI is Ubuntu, while the classifiers say "OS Independent".
- Python 3.11, 3.12, 3.13 and 3.14 are all installed on this machine (`uv python list --only-installed`).

## Judging how something looks

### The graph viewer, `examples/viewer.html`

- **What it is.**
  - A single HTML page with inline CSS and JS (styles in its `<style>` block and in the `style` array passed to `cytoscape({...})`).
  - It loads cytoscape.js and its layout plugins from `cdn.jsdelivr.net`.
  - It shows a file made by:
    ```bash
    uv run fmql subgraph "MATCH (n) RETURN n" \
      --follow mentions --follow owner --follow contributors --follow relates_to \
      --depth '*' --ids-only --format cytoscape -w examples/vault_1 > /tmp/vault_1.cyjs
    ```
  - Its screens are described, with screenshots, in `design.md` and `.wanda/architecture/design/`.
- **Why an agent cannot judge it alone.**
  - **Nothing checks it.** No test opens the page, and there is no visual baseline.
  - **An agent can capture it but not settle it.** It can load the page in headless Chromium from this machine's Playwright cache (`~/Library/Caches/ms-playwright/`), driven by `uv run --no-project --with playwright==1.57.0` from a scratch folder outside the repository, as the design stage did.
  - **No two captures match.** The default layouts (`fcose`, `cose-bilkent`) are randomised, so a capture cannot be compared to an earlier one.
  - **The rest is judgment.** Whether labels are readable, edges and their colours tell apart, overlaps are acceptable, and the search highlight stands out is a person's call. On a small graph, `cy.fit` already zooms in until edge labels overlap.
  - **It needs the network.** The page needs jsDelivr reachable, and offline it fails with only a console error.
- **What a person does.**
  1. Runs `fmql subgraph … --format cytoscape`.
  2. Opens `examples/viewer.html` from disk in a browser and loads or drops the `.cyjs` file.
  3. Looks at the layouts, the labels, the colours, the search highlight and the `hide isolated nodes` filter.
- **How it is done now.** By hand, following `examples/README.md` ("Visualize the graph").

### The README visuals and the hero GIF

- **What it is.**
  - `packages/fmql/README.md` is the PyPI description of `fmql`; the root `README.md` is a symlink to it. `packages/fmql-semantic/README.md` is the PyPI description of `fmql-semantic`.
  - The core README shows:
    - the hero GIF `packages/fmql/docs/hero.gif`, a 954×455, about 46-second terminal recording;
    - shields.io badges and the CI badge.
- **Why an agent cannot do it alone.**
  - **The GIF was recorded by hand from a live session.** It shows:
    1. `bat` on a task file;
    2. a semantic `fmql search` piped into `fzf -m`;
    3. an `fmql update` answering its `Apply these changes? [y/N]` prompt;
    4. `git diff`.
  - **Re-recording needs what an agent lacks:** an interactive terminal, a real embedding provider (see above) and a recorder.
  - **Nothing in the repository holds the recording.** There is no recording script or source (no VHS `.tape` or similar), and no recorder (`vhs`, `asciinema`) is installed on this machine.
  - **Whether it still matches the CLI is judged by watching it.** Its alt text already describes a shorter flow than the one recorded.
  - **The rendered READMEs appear only off the machine.** They show on GitHub after a push to `main`, and on PyPI only after a release.
- **What a person does.**
  - Records a new GIF when the CLI it shows changes.
  - Looks at the README on GitHub and on the PyPI project page after a release.
- **How it is done now.** By hand. The recording tool used is not recorded anywhere.

### The CLI in a real terminal

- **What it is.**
  - The `fmql` command in `packages/fmql/src/fmql/cli/`.
  - Most of its output is plain text with no colour, and the tests in `packages/fmql/tests/cli/` check it as strings through `typer.testing.CliRunner`. An agent can run every command and read the same text.
- **Why an agent cannot judge it alone.** Some of it appears only in an interactive terminal, which an agent's shell is not:
  - Typer's Rich help and error panels, whose wrapping and colour follow the terminal's width and colour support;
  - the tqdm progress bar of `fmql index --backend semantic`, shown only when stderr is a terminal;
  - the `Apply these changes? [y/N]` confirm prompt, read from `/dev/tty`. Without a terminal it fails with `error: no terminal for confirmation; use --yes`.
- **What a person does.** Runs the commands in their own terminal and judges how the help, the progress bar and the prompt read.
- **How it is done now.** By hand. `docs/changelog/0001.md` records one such pass ("Smoke-tested by hand on a synthetic workspace").
