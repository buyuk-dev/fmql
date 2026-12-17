---
$schema: wanda-ide/spec/1
id: '0013'
title: 'Fix docs/plugins.md where it disagrees with the code'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The `fmql index` usage in docs/plugins.md takes the workspace with `--workspace` or `-w`, the current folder by default.'
    state: open
  - id: ac-2
    text: 'docs/plugins.md calls the command `fmql list-backends`, with `--format text` or `--format json`.'
    state: open
  - id: ac-3
    text: 'docs/plugins.md shows the output the command prints: a line per backend with its name, kind, version and class, or a JSON row per backend that says whether it loaded.'
    state: open
  - id: ac-4
    text: 'The pipe example in docs/plugins.md uses only commands and options that exist, such as `fmql search ... --format paths` piped into `fmql update ''<Cypher SET>'' - -w ./board`.'
    state: open
  - id: ac-5
    text: 'docs/plugins.md says that `grep` searches the body, then the frontmatter written out as YAML, as text in any case.'
    state: open
  - id: ac-6
    text: 'docs/plugins.md says that `grep` returns its hits in document order.'
    state: open
  - id: ac-7
    text: 'docs/plugins.md says that `grep` takes only the options `regex` and `case_sensitive`, and refuses any other.'
    state: open
  - id: ac-8
    text: 'docs/plugins.md names the two protocols, `ScanSearch` and `IndexedSearch`, where it now names one `SearchIndex` protocol.'
    state: open
  - id: ac-9
    text: 'docs/plugins.md says that a hit''s `packet_id` is the document''s path from the workspace root.'
    state: open
  - id: ac-10
    text: 'docs/plugins.md says that CI requires 84% coverage for fmql and none for fmql-semantic.'
    state: open
  - id: ac-11
    text: 'docs/plugins.md marks its Migration, Implementation checklist and Open questions sections as the record of the 0.2.0 work.'
    state: open
  - id: ac-12
    text: 'Only docs/plugins.md changes.'
    state: open
---

# Fix docs/plugins.md where it disagrees with the code

## Goal

docs/plugins.md differs from the code in its commands, its pipe example, the grep backend, the protocols and the coverage gates, and its plan sections read as work still to do. Fix it.
