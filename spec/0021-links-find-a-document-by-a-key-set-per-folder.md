---
id: '0021'
title: 'Links find a document by a key field set per folder in WORKSPACE.md'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [links, resolvers]
ac:
  - id: ac-1
    text: '`keys` in the `fmql` block of WORKSPACE.md maps a folder to a field, such as `spec: id`, and that field becomes the key of the documents in that folder, not its subfolders.'
    state: open
  - id: ac-2
    text: 'A wiki link such as `[[42]]` in a document of a keyed folder finds the document in that folder whose key is 42.'
    state: open
  - id: ac-3
    text: 'A wiki link that names a keyed folder and a key, such as `[[docs/decisions/30]]`, finds the document in that folder whose key is 30.'
    state: open
  - id: ac-4
    text: 'A wiki link that matches a path or a file name finds the same document it finds today.'
    state: open
  - id: ac-5
    text: 'A field bound to the new `key` resolver, such as `resolvers: {depends_on: key}`, finds each value by the key of its own document''s folder.'
    state: open
  - id: ac-6
    text: 'Keys that read as the same whole number match, so `42`, `''42''` and `''0042''` name one document.'
    state: open
  - id: ac-7
    text: 'When two documents in one keyed folder share a key, a link picks the first by path, and `--diagnose` warns and names both, as it does for two files of one name.'
    state: open
  - id: ac-8
    text: 'A `keys` that is not a mapping of folders to field names is refused when the workspace loads, with a message naming WORKSPACE.md.'
    state: open
  - id: ac-9
    text: 'The README''s WORKSPACE.md section describes `keys` with an example.'
    state: open
---

# Links find a document by a key field set per folder in WORKSPACE.md

## Goal

Let a document name another by a short key, such as a task's number, instead of its path or file name. It works like a primary key in SQL, set for each folder in WORKSPACE.md.

## Notes

A key belongs to a folder because one workspace can number several kinds of document on their own: Wanda IDE's task 30 and ADR 30 are two documents.

## Decisions

- [x] A key is set per folder, in the `fmql` block of WORKSPACE.md.
- [ ] A link tries a path first, then a file name, then the key, so every link that works today finds the same document.
- [ ] Keys that read as the same whole number match, so specs whose ids are padded and quoted, such as `'0042'`, work as they are.
