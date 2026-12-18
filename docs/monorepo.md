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

CI is tag-driven. A push of `core-v*` publishes the core package to PyPI. A push of `semantic-v*` publishes the semantic package. Other packages are untouched.

Each release is independent. No forced cross-package version bumps.

## CI

Every PR runs tests for all packages. This is intentional — the monorepo's main value is catching cross-package breakage early, so the test suite should exercise that.

Separate jobs per package, parallelised. Failure in one doesn't block visibility into the others.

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
