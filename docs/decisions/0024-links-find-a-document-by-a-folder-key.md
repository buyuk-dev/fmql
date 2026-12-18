---
id: 0024
title: Links find a document by a key set per folder
status: accepted
date: 2026-12-18
context_task: 0021
---

## Context

A document often names another by a short number, such as a task's id, rather than by its path or file name. The `id` resolver finds such a value anywhere in the workspace, but one workspace can number several kinds of document on their own (task 30 and ADR 30), and a wikilink `[[30]]` only ever matched a file name. Spec ids are also often padded and quoted (`id: '0042'`), which the `id` resolver does not match to `42`.

## Decision

- `fmql.keys` in `WORKSPACE.md` maps a folder to a field (`spec: id`). The field is the key of each document directly in that folder, not in its subfolders. Folders are workspace-relative and normalized (`spec/`, `./spec` and `spec` are one folder; `.` or an empty string is the root). Anything but a mapping of folders to non-empty field names, or two entries that normalize to one folder (`spec` and `spec/`, of which one would be dropped), raises `ConfigError` naming `WORKSPACE.md` at load.
- A key is matched in a normalized form (`fmql.keys.normalize_key`): an int, or text of ASCII digits, is the whole number it reads as, so `42`, `'42'` and `'0042'` are one key. The whole number is kept as its digits without leading zeros, never read into an `int`, so digit text of any length matches (Python refuses to read more than 4300 digits into an `int`). An int Python will not write out in decimal, which a long `0x` literal can give, is no key, so no value makes the lookup fail. Other text matches as it is, stripped. `None`, bools, floats, dates, lists and mappings are never keys.
- The workspace builds one lazy index of `(folder, key) → [packet ids by path]`, cleared on `rescan`, and answers `Workspace.find_by_key(folder, key)`.
- A wikilink tries a key last, after a path and a file name, so every link that resolves today resolves the same way:
  - `[[42]]` (no `/`) tries the key in the folder of the document that holds the link. `resolve_wikilink` takes that document as a new optional `source` argument; every caller in fmql passes it. Without a source there is no folder, and no key is tried.
  - `[[docs/decisions/30]]` (a `/`) tries the last segment as a key in the folder before it, workspace-relative, from any document.
- A new `key` resolver finds a frontmatter value by the key of its own document's folder (`resolvers: {depends_on: key}`). It looks in no other folder.
- When two documents in one folder share a key, the first by path wins, and `--diagnose` names both:
  - For a link, as for two files of one name: the resolution carries both as candidates, and the existing "ambiguous" wikilink warning names both.
  - For a value bound to the `key` resolver, `KeyResolver.candidates` gives every document of the key, and `diagnose_shared_keys` turns a value with more than one into an ambiguous `WikilinkDiagnostic`, the shape a link's diagnostic has, printed as `warning: key 5 in spec/c.md (field 'depends_on') is ambiguous; picked spec/a.md (alternates: spec/b.md)`. A key is the one place a folder is expected to name one document, so a shared key is a mistake worth reporting; `id` and `uuid` values stay as they are.

## Consequences

- `[[0021]]` in a spec finds `spec/0021-some-title.md` through its `id`, without renaming files.
- A file whose name is a key's text shadows the key, wherever it is in the workspace, since the file-name lookup is workspace-wide: `spec/2.md` wins over the spec whose `id` is 2, and so does `other/2.md` for `[[2]]` in a document of `spec/`. This is the price of keeping today's links unchanged.
- `--diagnose` reports a shared key wherever it is used, by a link or a `key`-resolver value, at the cost of one more scan of a field bound to `key`.
- Markdown inline links (`[x](path)`) do not try keys: they name a path, and their resolution is unchanged.
