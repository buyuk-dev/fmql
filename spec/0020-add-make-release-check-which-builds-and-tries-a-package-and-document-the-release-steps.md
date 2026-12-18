---
$schema: wanda-ide/spec/1
id: '0020'
title: 'Add make release-check, which builds and tries a package, and document the release steps'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: ['0015']
tags: [onboarding, release]
ac:
  - id: ac-1
    text: '`make release-check PKG=<package>` checks one package, `fmql` or `fmql-semantic`.'
    state: done
  - id: ac-2
    text: 'The release check fails when the package''s CHANGELOG has no entry for its current version.'
    state: done
  - id: ac-3
    text: 'The release check fails when the clone already has the tag that would release the package''s current version.'
    state: done
  - id: ac-4
    text: 'The release check runs the project''s lint and tests, and fails when either fails.'
    state: done
  - id: ac-5
    text: 'The release check stops at its first failure and says what failed.'
    state: done
  - id: ac-6
    text: 'When every check passes, the release check prints the commands a person runs to tag and push the release.'
    state: done
  - id: ac-7
    text: 'The release check creates no tag and pushes or uploads nothing.'
    state: done
  - id: ac-8
    text: '`make help` lists `release-check`.'
    state: done
  - id: ac-9
    text: '`make release-check` builds the package''s sdist and wheel in a folder outside the repository.'
    state: done
  - id: ac-10
    text: 'The release check installs that wheel into a fresh virtual environment.'
    state: done
  - id: ac-11
    text: 'For `fmql-semantic`, the release check installs `fmql` from a wheel built in the same clone, not from PyPI.'
    state: done
  - id: ac-12
    text: 'The release check fails unless the installed package reports the version being released.'
    state: done
  - id: ac-13
    text: 'The release check fails unless the installed package''s search backend loads.'
    state: done
  - id: ac-14
    text: 'The release check fails unless the wheel holds the package and the entry point that registers its search backend.'
    state: done
  - id: ac-15
    text: 'A failed build or install fails the release check and says which one failed.'
    state: done
  - id: ac-16
    text: 'The release flow in docs/monorepo.md lists every release step in order, from the version bump to checking the package''s page on PyPI.'
    state: done
  - id: ac-17
    text: 'docs/monorepo.md says that an agent may prepare a release on a branch, up to a passing `make release-check`.'
    state: done
  - id: ac-18
    text: 'docs/monorepo.md says that a person does every release step from the merge to `main` onward.'
    state: done
runs:
  - 20261218T004005Z-0020-add-make-release-check-which-builds-and-tries-a-package-and-document-the-release-steps
---

# Add make release-check, which builds and tries a package, and document the release steps

## Goal

Make the checking part of a PyPI release one command an agent can run, which builds the package and tries it the way a user installs it. Write down every release step and who does it, so that a person's part shrinks to deciding, tagging and watching the publish run.

## Notes

The repository root holds old, ignored build leftovers, which a build there would mix in. Installed alone, `fmql-semantic` pulls `fmql` from PyPI, and the check would then miss the pair being released. For `fmql-semantic`, `fmql version` prints the core's version; the semantic backend reports its own version in `fmql list-backends --format json`.

The steps, in order: bump the version, add the CHANGELOG entry, run `make release-check`, merge to `main`, create and push the tag, watch the publish run, then check the package's page on PyPI.

## Report

Tests: `uv run pytest scripts/tests/test_release_check.py` (24 passed). End-to-end run: `uv run python scripts/release_check.py fmql-semantic` with `make` stubbed on PATH (so the lint and test steps did not run the whole suite), which built, installed and checked fmql-semantic 0.1.3 for real and passed.

- ac-1: `make release-check PKG=<package>` runs `scripts/release_check.py $(PKG)`, whose argparse accepts only `fmql` or `fmql-semantic`; checked by `make release-check PKG=nope` and `make release-check` (both refused with the choices, exit 2), `make release-check PKG=fmql` and `scripts/tests/test_release_check.py::test_unknown_package_is_refused`.
- ac-2: `check_changelog` needs a `## [<version>]` heading in the package's CHANGELOG; `test_changelog_without_an_entry_for_the_version_fails` (no entry, an older one, `0.1.30` for `0.1.3`) and `test_changelog_with_an_entry_for_the_version_passes`.
- ac-3: `check_no_tag` fails when `git tag --list <tag>` finds the tag; `test_tag_check_fails_only_when_the_clone_has_the_tag` (real git repo), and `make release-check PKG=fmql` here fails with "the clone already has tag core-v0.3.0".
- ac-4: the check runs `make lint` then `make test` and fails naming either; `test_check_stops_at_the_first_failure_and_says_what_failed[lint-…]` and `[tests-…]`, and the end-to-end run's log shows both steps run in order.
- ac-5: each step raises `CheckFailed` naming what failed and `main` prints "Release check failed: <what>" and exits 1; `test_check_stops_at_the_first_failure_and_says_what_failed` (the failing step's command is the last one run, for lint, tests, build and install), `test_failed_command_fails_naming_what_failed`, `test_missing_command_fails_naming_what_failed`; `make release-check PKG=fmql` stops at the tag step without running lint.
- ac-6: on success `main` prints `release_commands`: `git switch main`, `git pull --ff-only`, `git tag -a <tag> -m "<package> <version>"`, `git push origin <tag>`, then the PyPI page; `test_release_commands_tag_and_push_the_release` and the end-to-end run's output.
- ac-7: the only git command the check runs is `git tag --list <tag>`, and none has push, publish or upload; `test_check_tags_pushes_and_uploads_nothing` for both packages, and the end-to-end run left `git tag` unchanged (diffed before and after).
- ac-8: `make help` lists `release-check PKG=<package>` with what it does; checked by running `make help`.
- ac-9: `build` runs `uv build --no-sources --out-dir <tempdir>/dist/<package>` and needs one sdist and one wheel there; the temp folder comes from `tempfile` (outside the repository, removed afterwards). `test_semantic_check_builds_outside_the_repo_and_installs_this_clones_fmql`, and the end-to-end run built `fmql_semantic-0.1.3.tar.gz` and its wheel under `$TMPDIR`, with `git status` showing no build output in the repository.
- ac-10: `install` creates a fresh `uv venv` in the temp folder and `uv pip install`s the wheels into it; the end-to-end run's log shows the venv created and the wheels installed.
- ac-11: for `fmql-semantic` the check builds `fmql` too and installs both wheels in one `uv pip install`; the end-to-end run's log shows `+ fmql==0.3.0 (from file://…/dist/fmql/fmql-0.3.0-py3-none-any.whl)`, and `test_semantic_check_builds_outside_the_repo_and_installs_this_clones_fmql` checks both builds and the install's wheels.
- ac-12: `check_backend` fails unless the package's backend in the installed `fmql list-backends --format json` reports the version being released; `test_backend_missing_unloaded_or_at_another_version_fails[…reports version 0.1.3, not 0.2.0]`, and the end-to-end run passed with 0.1.3.
- ac-13: `check_backend` fails unless that backend is listed and loaded; `test_backend_missing_unloaded_or_at_another_version_fails` (not loaded, and missing) and `test_backend_loaded_at_the_version_passes`.
- ac-14: `check_wheel` fails unless the wheel holds `<module>/__init__.py` and its `entry_points.txt` registers the backend under `fmql.search_index`; `test_wheel_without_the_package_fails`, `test_wheel_without_the_backend_entry_point_fails`, `test_wheel_with_the_package_and_its_entry_point_passes` (both packages); the end-to-end run passed it on the real wheels.
- ac-15: a failed build fails with "build of <package> failed …", a failed install with "install of <wheels> failed …"; `test_check_stops_at_the_first_failure_and_says_what_failed[build of fmql-semantic-…]` and `[install of-…]`, `test_missing_command_fails_naming_what_failed`.
- ac-16: docs/monorepo.md's Release flow lists seven numbered steps in order: bump the version, add the CHANGELOG entry, run `make release-check`, merge to `main`, create and push the tag, watch the publish run, check the package's page on PyPI.
- ac-17: docs/monorepo.md says "An agent may prepare a release on a branch: steps 1 to 3, up to a passing `make release-check`."
- ac-18: docs/monorepo.md says "A person does every step from the merge to `main` onward, steps 4 to 7"; design choices recorded in docs/decisions/0028-release-check-builds-and-installs-outside-the-repository.md.
