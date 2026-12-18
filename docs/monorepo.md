# fmql Monorepo — Quick Spec

**What:** Convert the `fmql` repo to host multiple related packages. First one stays `fmql` (core). The second, `fmql-semantic`, has been released: its first release was tagged `semantic-v0.1.0`. More may follow.

**Why:** Protocol evolution between core and plugins is easier when they live in one repo. One CI, one set of tooling, atomic cross-package changes.

## Layout

```
fmql/                       # repo root (github.com/buyuk-dev/fmql)
├── README.md               # symlink to packages/fmql/README.md — shown on GitHub homepage
├── LICENSE                 # MIT, covers all packages
├── packages/
│   ├── fmql/               # the core package (formerly repo root contents)
│   │   ├── README.md       # shipped to PyPI as fmql's package description
│   │   ├── CHANGELOG.md
│   │   └── pyproject.toml
│   └── fmql-semantic/      # plugin, released on its own tags (semantic-v*)
│       ├── README.md       # shipped to PyPI as fmql-semantic's description
│       ├── CHANGELOG.md
│       └── pyproject.toml
└── docs/                   # cross-package design docs
```

Each `packages/*` directory is fully self-contained: own `pyproject.toml`, own version, own `CHANGELOG.md`, own README.

## Tooling

**uv workspaces** tie the packages together for local development. A top-level `pyproject.toml` declares the workspace members. `uv sync` at the root installs everything with local source links, so edits to `fmql` are immediately visible to `fmql-semantic` without reinstalling.

Published packages depend on each other normally via PyPI version specifiers. The workspace link is a dev-time convenience, invisible to end users.

## Versioning

Each package versions independently. Core can be at 0.3.0 while semantic is at 0.1.0.

Git tags encode which package is being released: `core-v0.2.0`, `semantic-v0.1.0`. No unprefixed version tags.

## Release flow

CI is tag-driven. A push of `core-v*` publishes the core package to PyPI (`.github/workflows/publish-core.yml`). A push of `semantic-v*` publishes the semantic package (`publish-semantic.yml`). Other packages are untouched. Each workflow first checks that the tagged commit is on `main` and that the tag's version matches the package's `pyproject.toml`. It then runs the lint and tests that CI runs for its package (the `.github/actions/check-package` action, which `ci.yml` uses too), and builds and publishes only when all of these pass.

Each release is independent. No forced cross-package version bumps.

A release takes these steps, in this order (`<package>` is `fmql` or `fmql-semantic`):

1. **Check the plugin's `fmql` floor** (plugins only; skip it for `fmql`). Does the plugin rely on `fmql` changes that are not on PyPI yet? If not, go on to step 2. If so, release `fmql` first, with these same steps; then raise the plugin's `fmql>=` requirement in `packages/<plugin>/pyproject.toml` to that `fmql` version, and only then release the plugin. `make release-check` installs the plugin with an `fmql` wheel built from the same clone, so it passes either way, but a user's `pip install` takes `fmql` from PyPI and gets the older version (ADR 0029, ADR 0034).
2. **Bump the version** in `packages/<package>/pyproject.toml`, on a branch.
3. **Add the CHANGELOG entry**: a `## [<version>] - <date>` section at the top of `packages/<package>/CHANGELOG.md`.
4. **Run `make release-check PKG=<package>`** and fix what it reports until it passes. In order, it checks that the CHANGELOG has an entry for the version, that the clone does not have the release's tag yet, and that `make lint` and `make test` pass. It runs the tests as CI does: with `CI` and `GITHUB_ACTIONS` set to `true`, as GitHub Actions sets them, so a test that fails only on CI fails the check too (ADR 0037). It then builds the package's sdist and wheel in a temporary folder outside the repository, checks that the wheel holds the package and the entry point that registers its search backend, runs `twine check --strict` on the sdist and wheel (with the twine version the publish workflows' upload action runs, `pypa/gh-action-pypi-publish`: twine 7.0.0 for v1.14.3, so a package the upload would refuse fails here; raise both together, ADR 0041), and installs the wheel into a fresh virtual environment, with its dependencies from PyPI (for `fmql-semantic`, together with an `fmql` wheel built from the same clone, not `fmql` from PyPI). Last, it checks that the installed package's search backend loads and reports the version being released. It stops at the first failure and says what failed. It creates no tag and pushes or uploads nothing; when every check passes, it prints the commands for step 6.
5. **Merge the branch to `main`.**
6. **Create and push the tag** on `main`: `core-v<version>` for `fmql`, `semantic-v<version>` for `fmql-semantic`. For `fmql-semantic` 0.1.3:

   ```
   git switch main
   git pull --ff-only
   git tag -a semantic-v0.1.3 -m "fmql-semantic 0.1.3"
   git push origin semantic-v0.1.3
   ```

7. **Watch the publish run** (`Publish core` or `Publish semantic`) in the repository's GitHub Actions until it succeeds.
8. **Check the package's page on PyPI** (`https://pypi.org/project/<package>/`): it shows the new version, and `pip install <package>==<version>` installs it.

An agent may prepare a release on a branch: steps 1 to 4, up to a passing `make release-check`. A person does every step from the merge to `main` onward, steps 5 to 8: merging, tagging, watching the publish run and checking PyPI. The tag push uploads to PyPI, and PyPI never takes the same version twice, so that decision stays with a person.

## CI

Every PR runs tests for all packages. This is intentional — the monorepo's main value is catching cross-package breakage early, so the test suite should exercise that.

Separate jobs per package, parallelised. Failure in one doesn't block visibility into the others.

On CI, `GITHUB_ACTIONS` is set, and Typer styles help and error messages when it sees it (or `FORCE_COLOR` or `PY_COLORS`). The tests keep them plain whichever is set: an autouse fixture in each package's `tests/conftest.py` turns the styling off, so a test that looks for an option in help finds it on CI as it does on a developer's machine (ADR 0037).

## Changelogs

Per-package only. Each `packages/*/CHANGELOG.md` tracks that package's releases in isolation. No top-level aggregate — anyone who wants a cross-package view uses the git log.

## READMEs

The top-level `README.md` is a link to the core package's README: a symbolic link to `packages/fmql/README.md`. That file is the GitHub homepage and also fmql's PyPI page, so the repository and PyPI show one page.

Each other `packages/*/README.md` is shipped to PyPI as that package's description. It is focused on that package alone, written as if it were the only thing in the repo.

## Issues and discussions

Use GitHub labels to tag issues by package (`package:core`, `package:semantic`). Users filing from the wrong PyPI page get redirected via labels, not asked to re-file elsewhere.

## Migration (done)

One-time work, done when `fmql-semantic` was ready to ship. Every step below is done; this list is the record of it:

1. Moved the `fmql` source into `packages/fmql/` with `git mv`, to keep its history across the rename.
2. Added the top-level workspace config and monorepo README.
3. Adopted the `core-v*` tag convention; the old `v*` tags are historical.
4. Added `packages/fmql-semantic/` alongside.
5. Updated the CI workflows to the new tags (`publish-core.yml` publishes on `core-v*`, `publish-semantic.yml` on `semantic-v*`), along with the repo settings (branch protections, tag rulesets) that follow the tagging convention.

Nothing changed for existing users installing the `fmql` package: the first release under the new tags, `core-v0.2.0`, landed on PyPI the same way earlier releases did, and `fmql-semantic` followed as `semantic-v0.1.0`.
