---
id: '0010'
title: Align the semantic README with the CLI
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The "Use" block (line 77) builds the index with `fmql index -w ./my-notes --backend semantic`; the current `fmql index ./my-notes --backend semantic` fails with `Got unexpected extra argument (./my-notes)`.'
    state: open
  - id: ac-2
    text: 'Lines 57–60 say that a dotenv file passed with `--option env=` copies every key it holds, `FMQL_*` keys included, into `os.environ` without overriding keys that are already set.'
    state: open
  - id: ac-3
    text: 'Only `packages/fmql-semantic/README.md` changes.'
    state: open
---

# Align the semantic README with the CLI

## Goal

Make `packages/fmql-semantic/README.md`, the PyPI page of `fmql-semantic`, say what the code does, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`packages/fmql-semantic/README.md`").

- **`fmql index` takes no positional workspace (ac-1).** `index_cmd` in `packages/fmql/src/fmql/cli/cmd_index.py` has only options; the workspace is `--workspace/-w` (default: the current directory). Run: `.venv/bin/fmql index ./ws --backend semantic` printed Typer's `Got unexpected extra argument (./ws)` panel. The search line below it already uses `--workspace`.
- **Dotenv keys (ac-2).** `resolve_config` in `packages/fmql-semantic/src/fmql_semantic/config.py` (around line 156) runs `os.environ.setdefault(key, value)` for every parsed key, after reading the `FMQL_*` ones into the config. The 0.1.1 entry of `packages/fmql-semantic/CHANGELOG.md` says the same ("publishes every key from the dotenv file to `os.environ`"), so the README's "non-`FMQL_*` keys" is the slip, not the code. `packages/fmql-semantic/tests/test_config.py` (`test_dotenv_publishes_provider_vars_to_environ`, `test_dotenv_does_not_override_existing_environ`) covers the provider-key side.
- The rest was checked and holds: the precedence (environment, then dotenv, then `--option`), the variables and their defaults (`Config` in `config.py`: batch 100, concurrency 4, max tokens 8000, rerank top-n 50), the `--option` keys per kind (`_BUILD_KEYS`, `_QUERY_KEYS`), the default location `<workspace>/.fmql/semantic.db`, incremental builds, per-batch commits, and model and dimension pinning (`storage/writer.py`, `storage/meta.py`).
