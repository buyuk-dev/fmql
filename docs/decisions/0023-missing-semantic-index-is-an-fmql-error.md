---
id: 0023
title: A missing semantic index is an fmql error
status: accepted
date: 2026-12-18
context_task: 0038
---

## Context

`fmql search --backend semantic --index <missing file>` ended in a traceback and exit code 1: `open_db` raised the built-in `FileNotFoundError`, which `search_cmd` does not catch. It catches `FmqlError` and `ValueError`, prints one `error:` line and exits with code 2.

Two ways to fix it:

- Make `search_cmd` (and `index_cmd`) catch `OSError` too. Every backend's I/O failures would then become one-line errors, and a bug that raises `OSError` for another reason would be hidden by it.
- Have the plugin raise an fmql error for the case it knows about.

## Decision

`open_db` raises `IndexNotFoundError`, defined in `fmql_semantic/errors.py`. It subclasses both `BackendUnavailableError` (so it is an `FmqlError`, and the CLI prints `error: index not found: <path>` and exits with code 2) and `FileNotFoundError` (so code that caught the built-in one, such as `SemanticBackend.info`, is unchanged). The core CLI does not change.

## Consequences

- Any other `OSError` from the plugin still ends in a traceback; each one needs its own decision.
- The plugin keeps its rule that its errors are fmql errors, which a test checks.
