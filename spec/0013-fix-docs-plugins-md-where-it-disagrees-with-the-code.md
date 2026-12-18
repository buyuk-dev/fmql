---
$schema: wanda-ide/spec/1
id: '0013'
title: 'Fix docs/plugins.md where it disagrees with the code'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The `fmql index` usage in docs/plugins.md takes the workspace with `--workspace` or `-w`, the current folder by default.'
    state: done
  - id: ac-2
    text: 'docs/plugins.md calls the command `fmql list-backends`, with `--format text` or `--format json`.'
    state: done
  - id: ac-3
    text: 'docs/plugins.md shows the output the command prints: a line per backend with its name, kind, version and class, or a JSON row per backend that says whether it loaded.'
    state: done
  - id: ac-4
    text: 'The pipe example in docs/plugins.md uses only commands and options that exist, such as `fmql search ... --format paths` piped into `fmql update ''<Cypher SET>'' - -w ./board`.'
    state: done
  - id: ac-5
    text: 'docs/plugins.md says that `grep` searches the body, then the frontmatter written out as YAML, as text in any case.'
    state: done
  - id: ac-6
    text: 'docs/plugins.md says that `grep` returns its hits in document order.'
    state: done
  - id: ac-7
    text: 'docs/plugins.md says that `grep` takes only the options `regex` and `case_sensitive`, and refuses any other.'
    state: done
  - id: ac-8
    text: 'docs/plugins.md names the two protocols, `ScanSearch` and `IndexedSearch`, where it now names one `SearchIndex` protocol.'
    state: done
  - id: ac-9
    text: 'docs/plugins.md says that a hit''s `packet_id` is the document''s path from the workspace root.'
    state: done
  - id: ac-10
    text: 'docs/plugins.md says that CI requires 84% coverage for fmql and none for fmql-semantic.'
    state: done
  - id: ac-11
    text: 'docs/plugins.md marks its Migration, Implementation checklist and Open questions sections as the record of the 0.2.0 work.'
    state: done
  - id: ac-12
    text: 'Only docs/plugins.md changes.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Fix docs/plugins.md where it disagrees with the code

## Goal

docs/plugins.md differs from the code in its commands, its pipe example, the grep backend, the protocols and the coverage gates, and its plan sections read as work still to do. Fix it.

## Report

- ac-1: The usage is now `fmql index --backend NAME [OPTIONS]` with `-w, --workspace PATH  Workspace root. Default: the current folder.`, matching `uv run fmql index --help`; the old positional form `fmql index <dir> --backend grep` fails with "Got unexpected extra argument" (exit 2).
- ac-2: The section and the intro now call the command `fmql list-backends [--format {text,json}]` (registered in cli/main.py, choices from `fmql list-backends --help`) instead of `fmql index list-backends`.
- ac-3: The section shows the real output of `uv run fmql list-backends` (one tab-separated line per backend: name, kind, version, class) and of `--format json` (one row per backend with `loaded`), and says a backend that fails has `"loaded": false` and an `"error"`, or `(unloadable: ...)` in text, as cmd_index.py and registry.py do.
- ac-4: The pipe is now `fmql search "authentication" -w ./board -k 50 --format paths | fmql update 'MATCH (t) WHERE t.status <> "done" AND t.priority > 2 SET t.status = "triage"' - -w ./board`, replacing the nonexistent `fmql query --stdin`; run as written on a temp board under a pty and answered `y`, both commands exited 0, "2 changed", and the two right files were edited.
- ac-5: The grep bullet says it searches the body, then the frontmatter written out as YAML, one `key: value` per line, both as text in any letter case (search/backends/grep.py); on a temp board `"status: done"` hit only frontmatter and `"STATUS: TRIAGE"` matched.
- ac-6: The grep bullet says it returns hits in document order (sorted by path), with no ranking; grep.py loops over `sorted(workspace.packets)` and the search output came out sorted.
- ac-7: Added that `regex` and `case_sensitive` are grep's only options and any other is refused; `fmql search x --option fuzzy=true` gave "unknown grep options: ['fuzzy']. Allowed: ['case_sensitive', 'regex']." and exit 2.
- ac-8: The intro, principle 1 ("Two protocols, many backends") and the heading "The protocols" now name `ScanSearch` and `IndexedSearch`, as search/protocol.py defines them; `grep -c 'SearchIndex\b' docs/plugins.md` gives 0.
- ac-9: The contract says a hit's `packet_id` is the document's path from the workspace root with `/` separators (e.g. `tasks/a.md`), as workspace.py builds it (`relative_to(self.root).as_posix()`); `fmql search` printed ids like `tasks/a.md`.
- ac-10: Replaced "Coverage: ≥90%" with CI failing fmql under 84% and setting no floor for fmql-semantic, checked in .github/workflows/ci.yml (`cov_threshold` "84" and "0" passed to `--cov-fail-under`) and the Makefile's `cov` target (`--cov-fail-under=84`).
- ac-11: A paragraph before Migration says the Migration, Implementation checklist and Open questions sections are the record of the 0.2.0 work (`core-v0.2.0`), kept as written then, with the code winning where they differ; the three headings now end in "(0.2.0 record)".
- ac-12: This task's edit touches docs/plugins.md alone (42 insertions, 23 deletions); checked with `git status --short` that every other changed file belongs to another task of the batch or is a task file.
