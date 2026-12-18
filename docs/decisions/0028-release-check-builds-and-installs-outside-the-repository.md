---
id: 0028
title: The release check builds and installs the package outside the repository
status: accepted
date: 2026-12-18
context_task: 0020
---

## Context

Task 0020 makes the checking part of a PyPI release one command, `make release-check PKG=<package>`, that an agent can run before a person merges and tags. The check must try the package the way a user installs it, and must never release anything itself.

Three facts shape it:

- The repository root holds old, ignored build leftovers; a build that writes into the repository could mix them in, and the publish workflows build into `../../dist`.
- `fmql-semantic` installed alone pulls `fmql` from PyPI, so a check of it would not try the pair being released.
- For `fmql-semantic`, `fmql version` prints the core's version; each package's own version shows only in its search backend's entry in `fmql list-backends --format json`.

## Decision

- The check is a Python script, `scripts/release_check.py`, which the Makefile target runs with the package name; argparse refuses any name other than `fmql` and `fmql-semantic`. Its tests sit in `scripts/tests/`, run by `make test`; `make lint` and `make format` cover `scripts/`. A script rather than Makefile recipes, because the wheel and listing checks need parsing, each failure has to name what failed, and the steps can be tested with the commands faked.
- The checks run cheapest first, so a forgotten CHANGELOG entry or an existing tag fails in a second: CHANGELOG entry (a `## [<version>]` heading), the tag not in the clone (`git tag --list`, local tags only), `make lint`, `make test`, build, wheel contents, install, the installed backend. Each raises `CheckFailed` with a message naming the step; the script prints it and exits 1, so the first failure stops the run.
- The build is `uv build --no-sources` from the package's folder into a temporary folder from `tempfile`, outside the repository and removed afterwards. `--no-sources` builds without the workspace link, as the publish workflow does. Each build writes to its own folder, and must yield exactly one sdist and one wheel.
- The wheel must hold `<module>/__init__.py` and, in its `entry_points.txt`, the package's backend under `fmql.search_index` (`grep` for `fmql`, `semantic` for `fmql-semantic`).
- The install is a fresh `uv venv` (on the interpreter that runs the check) and one `uv pip install` of the wheels. Every plugin is installed together with an `fmql` wheel built from the same clone: a wheel file named on the command line pins that distribution, so `fmql` does not come from PyPI. Dependencies do, so the check needs the network.
- One check covers both the version and the backend: the installed `fmql list-backends --format json` must list the package's backend as loaded, with the version being released. For `fmql` the `grep` backend reports `fmql.__version__`, which is what `fmql version` prints; for `fmql-semantic` the `semantic` backend reports its own version.
- The script runs no `git tag` other than `--list`, no push and no upload. When every check passes it prints the commands to run on `main` once the branch is merged: `git switch main`, `git pull --ff-only`, `git tag -a <tag> -m "<package> <version>"` (annotated, like `core-v0.3.0`), `git push origin <tag>`.

## Consequences

- A passing check means the built wheel, installed from scratch beside this clone's `fmql`, loads and reports the right version, on the Python of the repository's `.venv` (3.11, from `.python-version`, as in CI). It does not try the other Python versions the package declares.
- CI's per-package jobs neither lint nor test `scripts/`; `make lint` and `make test`, which the workspace's checks and landing run, do.
- A new plugin package is one more `Package` entry (name, module, tag prefix, backend) in the script; it is installed with this clone's `fmql` without further change.
- `docs/monorepo.md` lists the release steps in order and who does them: an agent up to a passing `make release-check`, a person from the merge to `main` onward.
