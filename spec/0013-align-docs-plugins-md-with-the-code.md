---
id: '0013'
title: Align docs/plugins.md with the code
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The `fmql index` usage (line 172) takes the workspace through `--workspace/-w` (default: the current directory), not a positional `WORKSPACE`.'
    state: open
  - id: ac-2
    text: 'The `fmql index list-backends` section (lines 208–214) is `fmql list-backends [--format text|json]`, with the output it prints: one tab-separated `name`, `kind`, `version`, `module:Class` line per backend, or JSON rows `{name, class, loaded, kind, version}` and `{name, class, loaded: false, error}`.'
    state: open
  - id: ac-3
    text: 'The pipe example (lines 204–205) uses commands that exist, with no `fmql query --stdin` and no bare filter syntax: for example `fmql search … --format paths` piped into `fmql update ''<Cypher SET>'' - -w ./board`, or one `fmql query ''<Cypher>'' --search … --index semantic -w ./board`.'
    state: open
  - id: ac-4
    text: 'The `grep` section (lines 220–223) says what the built-in backend does: case-insensitive substring search over the body, then over the frontmatter dumped as YAML (not "body + title"); hits in packet-id order; only the options `regex` and `case_sensitive`, any other raising `ValueError`.'
    state: open
  - id: ac-5
    text: 'The opening (line 3) names the two protocols, `ScanSearch` and `IndexedSearch`, rather than a `SearchIndex` protocol, and "Semantics" (line 115) says that `packet_id` is the workspace-relative path.'
    state: open
  - id: ac-6
    text: '"Testing" (line 242) states the coverage gates CI enforces: 84% for `fmql` and 0 for `fmql-semantic`.'
    state: open
  - id: ac-7
    text: 'The plan sections ("Migration", "Implementation checklist", "Open questions") are marked as the record of the 0.2.0 work, or are brought in line: the checklist names `cli/cmd_index.py`, not `fmql/cli/index.py`, and the `fmql query --search` question records that the single-command form was built.'
    state: open
  - id: ac-8
    text: 'Only `docs/plugins.md` changes.'
    state: open
---

# Align docs/plugins.md with the code

## Goal

Make `docs/plugins.md`, the design of the search plugin system, describe the commands and backend that exist, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`docs/plugins.md`"). The document began as the implementation spec for 0.2.0; its protocol, types, entry points, errors and design principles still match `packages/fmql/src/fmql/search/` and are what plugin authors read, so it is treated as a living document.

- **`fmql index` (ac-1).** `index_cmd` in `packages/fmql/src/fmql/cli/cmd_index.py` has no positional argument; `fmql index ./ws …` fails with `Got unexpected extra argument`.
- **`list-backends` (ac-2).** Registered as a top-level command in `packages/fmql/src/fmql/cli/main.py`; output from `list_backends_cmd` in `cmd_index.py`. Run on this machine: `grep	scan	0.3.0	fmql.search.backends.grep:GrepBackend` and `semantic	indexed	0.1.3	fmql_semantic.backend:SemanticBackend`.
- **Pipe (ac-3).** `fmql query` takes Cypher or `-` (ids on stdin, with no filter); there is no `--stdin` option and no bare filter syntax since 0.3.0. `fmql update '<Cypher>' -` narrows MATCH to ids read on stdin (ADR 0019); `fmql query --search` runs a backend as a filter stage (`Query.search`). Run: `fmql search "T2" -w ws --format paths | fmql update 'MATCH (t) SET t.hit = true' - -w ws --dry-run` diffed only the hit.
- **grep (ac-4).** `packages/fmql/src/fmql/search/backends/grep.py`: lower-cases unless `case_sensitive`, searches `packet.body`, then the frontmatter through `dump_fast`, and walks `sorted(workspace.packets)`; unknown options raise `ValueError` ("unknown grep options"). `packages/fmql/tests/search/test_grep_frontmatter.py` and `test_grep_options.py` pin this.
- **Protocol names (ac-5).** `packages/fmql/src/fmql/search/protocol.py` defines `ScanSearch` and `IndexedSearch`; the 0.2.0 CHANGELOG entry removed `SearchIndex`. Packet ids are always workspace-relative POSIX paths (`Workspace`, `packages/fmql/src/fmql/workspace.py`).
- **Coverage (ac-6).** `.github/workflows/ci.yml` matrix: `cov_threshold` `"84"` for `fmql` and `"0"` for `fmql-semantic`; `make cov` uses 84.
- **Plan sections (ac-7).** `fmql query --search` exists (`packages/fmql/src/fmql/cli/cmd_query.py`), though the open question answers "pipe". The CLI module is `cli/cmd_index.py`.
- The code snippet for `discover_backends` shows `@cache` and `_log_plugin_error`; `registry.py` uses a module-level `_cache` and `print` to stderr with the same behaviour. Rewriting the snippet is optional.
- `packages/fmql/src/fmql/search/conformance.py`'s docstring cites `docs/plugins_arch.md`, a name this file never had; that is code, so it stays out of this spec.
