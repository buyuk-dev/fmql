---
$schema: wanda-ide/spec/2
id: 21
title: 'Links find a document by a key field set per folder in WORKSPACE.md'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [links, resolvers]
ac:
  - id: ac-1
    text: '`keys` in the `fmql` block of WORKSPACE.md maps a folder to a field, such as `spec: id`, and that field becomes the key of the documents in that folder, not its subfolders.'
    state: done
  - id: ac-2
    text: 'A wiki link such as `[[42]]` in a document of a keyed folder finds the document in that folder whose key is 42.'
    state: done
  - id: ac-3
    text: 'A wiki link that names a keyed folder and a key, such as `[[docs/decisions/30]]`, finds the document in that folder whose key is 30.'
    state: done
  - id: ac-4
    text: 'A wiki link that matches a path or a file name finds the same document it finds today.'
    state: done
  - id: ac-5
    text: 'A field bound to the new `key` resolver, such as `resolvers: {depends_on: key}`, finds each value by the key of its own document''s folder.'
    state: done
  - id: ac-6
    text: 'Keys that read as the same whole number match, so `42`, `''42''` and `''0042''` name one document.'
    state: done
  - id: ac-7
    text: 'When two documents in one keyed folder share a key, a link picks the first by path, and `--diagnose` warns and names both, as it does for two files of one name.'
    state: done
  - id: ac-8
    text: 'A `keys` that is not a mapping of folders to field names is refused when the workspace loads, with a message naming WORKSPACE.md.'
    state: done
  - id: ac-9
    text: 'The README''s WORKSPACE.md section describes `keys` with an example.'
    state: done
runs:
  - 20261218T003954Z-0021-links-find-a-document-by-a-key-set-per-folder
---

# Links find a document by a key field set per folder in WORKSPACE.md

## Goal

Let a document name another by a short key, such as a task's number, instead of its path or file name. It works like a primary key in SQL, set for each folder in WORKSPACE.md.

## Notes

A key belongs to a folder because one workspace can number several kinds of document on their own: Wanda IDE's task 30 and ADR 30 are two documents.

## Decisions

- [x] A key is set per folder, in the `fmql` block of WORKSPACE.md.
- [x] A link tries a path first, then a file name, then the key, so every link that works today finds the same document.
- [x] Keys that read as the same whole number match, so specs whose ids are padded and quoted, such as `'0042'`, work as they are.

## Report

- ac-1: `fmql.keys` is read by `read_keys` in `packages/fmql/src/fmql/config.py` into `Workspace.keys`; `packages/fmql/src/fmql/keys.py` indexes only documents whose parent folder is keyed (`folder_of`), served by `Workspace.find_by_key`. Checked by `packages/fmql/tests/test_keys.py::test_keys_are_read_from_workspace_md`, `::test_key_names_documents_of_the_folder_not_its_subfolders` (a doc in `spec/sub/` is not found under `spec`), `::test_no_keys_finds_nothing`, `::test_read_keys_normalizes_folders`; all pass.
- ac-2: `resolve_wikilink` takes the linking document as `source` and, when no file name matches, looks the target up as a key in that document's folder (`_name_candidates` in `packages/fmql/src/fmql/wikilinks.py`); `edges.py` and `diagnostics.py` pass the source. Checked by `packages/fmql/tests/test_keys.py::test_link_by_key_in_its_own_folder`, `::test_body_link_by_key_is_a_mentions_edge`, `::test_link_by_key_outside_a_keyed_folder_finds_nothing`, and end to end by `packages/fmql/tests/cli/test_query_cmd_keys.py::test_cli_follows_a_link_by_key`; all pass.
- ac-3: a path-form link that matches no file tries its last segment as a key in the folder before it (`_path_candidates`). Checked by `packages/fmql/tests/test_keys.py::test_link_by_folder_and_key` (`[[docs/decisions/30]]`, `[[spec/0042]]`) and `::test_link_by_folder_and_key_needs_a_keyed_folder`; pass.
- ac-4: the key is tried only after the path and file-name lookups, which are unchanged. Checked by `packages/fmql/tests/test_keys.py::test_path_and_file_name_win_over_key` (`spec/2.md` wins over the spec whose id is 2, for `[[2]]` and `[[spec/2]]`); the existing `packages/fmql/tests/test_wikilinks.py` and `test_diagnostics_wikilinks.py` pass unchanged.
- ac-5: new `KeyResolver` in `packages/fmql/src/fmql/resolvers.py`, registered as `key` and exported from `fmql`; it calls `find_by_key` on its origin's folder. Checked by `packages/fmql/tests/test_keys.py::test_key_resolver_by_name`, `::test_key_resolver_finds_values_in_its_own_folder` (`resolvers: {depends_on: key}` resolves `42` to `'0042'` and drops `'0030'` from another folder), `::test_key_resolver_misses_outside_a_keyed_folder`; pass.
- ac-6: `normalize_key` in `packages/fmql/src/fmql/keys.py` reads ints and ASCII-digit text as the whole number, on both the stored key and the looked-up value. Checked by `packages/fmql/tests/test_keys.py::test_normalize_key` and `::test_keys_of_one_whole_number_match` (every pair of `42`, `'42'`, `'0042'` stored and looked up, by `find_by_key` and by link); pass.
- ac-7: the key index lists a shared key's documents by path, so a link picks the first and its resolution carries both as candidates, which `--diagnose` already reports as an ambiguous wikilink. Checked by `packages/fmql/tests/test_keys.py::test_shared_key_picks_first_by_path_and_is_ambiguous` and `packages/fmql/tests/cli/test_query_cmd_keys.py::test_cli_diagnose_names_both_documents_of_a_shared_key` (stderr: `wikilink [[5]] in spec/c.md (field 'mentions') is ambiguous; picked spec/a.md (alternates: spec/b.md)`); pass.
- ac-8: `read_keys` raises `ConfigError` (`WORKSPACE.md: fmql.keys must be a mapping of folders to field names, got list` / `... must map each folder to a field name, got 'spec': None`) when `Workspace` loads. Checked by `packages/fmql/tests/test_keys.py::test_malformed_keys_refused_at_load` (a list, a string, null, a folder with no field, an int field, an empty field) and `packages/fmql/tests/cli/test_query_cmd_keys.py::test_cli_refuses_malformed_keys_naming_workspace_md` (one error line, no traceback); pass.
- ac-9: `packages/fmql/README.md` (`README.md` links to it) has a `#### Keys` subsection under "Workspace configuration (`WORKSPACE.md`)" with a `keys` example and its rules; `keys` is in the WORKSPACE.md example, `key` in the resolver list, and the key fallback in the wikilink resolution rules. The skill (`packages/fmql/skills/fmql/SKILL.md`) lists the `key` resolver; its doc tests `test_skill.py::test_inline_flags_exist` and `::test_inline_command_names_real_options` pass. Design recorded in `docs/decisions/0024-links-find-a-document-by-a-folder-key.md`.
