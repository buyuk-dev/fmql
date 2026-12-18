---
$schema: wanda-ide/spec/2
id: 52
title: Document and test key links; reject conflicting keys in WORKSPACE.md
status: done
priority: 3
tags:
  - tech-debt
from: 0021-links-find-a-document-by-a-key-set-per-folder
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "--resolver help text omits the new key resolver (packages/fmql/src/fmql/cli/cmd_query.py:94). What is wrong: The `--resolver` help still reads `path | uuid | slug | id` in `cmd_query.py:94`, `cmd_update.py:33` and `cmd_subgraph.py:44`, though this change registers `key` as a fifth resolver name. Why it matters: `fmql <cmd> --help` is the CLI's own reference, and the skill points agents at it; a resolver missing from it is not discoverable there. What to do: The `--resolver` help of `fmql query`, `fmql update` and `fmql subgraph` lists `key` alongside path, uuid, slug and id."
    state: done
  - id: ac-2
    text: "ADR understates how widely a file name shadows a key (docs/decisions/0024-links-find-a-document-by-a-folder-key.md:27). What is wrong: The Consequences say a file whose name is a key's text shadows the key \"in its folder\", but the file-name lookup is workspace-wide: with `other/5.md` present, `[[5]]` in a document of keyed `spec/` resolves to `other/5.md`, not to the spec whose id is 5. Why it matters: A reader of the ADR (or the README Keys section, which says nothing on it) will expect only same-folder files to shadow a key and be surprised when a file elsewhere captures a key link. What to do: ADR 0024 and the README Keys section say that a file of that name anywhere in the workspace wins over the key, with the `other/5.md` example or one like it."
    state: done
  - id: ac-3
    text: "Two keys entries for one folder silently drop one; frontmatter and embed key links untested (packages/fmql/src/fmql/config.py:118). What is wrong: `read_keys` normalizes folders, so `spec: id` and `spec/: num` both become `spec` and the later one silently replaces the earlier (`Workspace.keys == {'spec': 'num'}`). Separately, no test covers a key found through a whole-value frontmatter wikilink (`edges.py:109`) or a body embed `![[42]]` (`edges.py:61`), both call sites this change altered to pass the source. Why it matters: A conflicting config is accepted without a word, so links quietly key on the wrong field; and reverting either altered call site would pass the suite. What to do: `read_keys` raises a ConfigError naming WORKSPACE.md and the folder when two entries normalize to one folder, with a test; tests show `depends_on: ['[[42]]']` and `![[42]]` in a keyed folder resolve by key."
    state: done
  - id: ac-4
    text: "README resolver lists omit key (packages/fmql/README.md:140). What is wrong: The --resolver flag list {path,uuid,slug,id} at line 140, and the Cypher resolve(v, '<name>') row at line 304 (path, uuid, slug, or id), still name four resolvers. Both accept key now, since they go through resolver_by_name. This is in the README, not the code help text that review-2 covers. Why it matters: A reader who checks these lists will not learn that key exists, and the resolver list under 'Traversal & resolvers' names key, so the README disagrees with itself. What to do: Both lists name key: the flag list as {path,uuid,slug,id,key}, and the Cypher row as path, uuid, slug, id, or key, so the README agrees with the resolver list under 'Traversal & resolvers'."
    state: done
  - id: ac-5
    text: "No test for a key in the root folder (packages/fmql/tests/test_keys.py:221). What is wrong: test_read_keys_normalizes_folders only checks that '' and '.' become '.'. No test keys a document at the root or looks one up, though ADR 0024 names the root as a supported folder. Why it matters: The root is the one folder with no parent segment, so folder normalization is the most likely thing to break there, and the suite would still pass. What to do: Add a test with a WORKSPACE.md that keys '.', then check that find_by_key('.', key) returns a root document and that [[key]] from another root document resolves to it."
    state: done
description: Help text and the README leave out the key resolver and misstate file shadowing, and a conflicting WORKSPACE.md keys entry is dropped without a word. Fix each and add the missing tests.
batch: debt-core
runs:
  - 20261218T193304Z-batch-debt-core-0052
---

# Document and test key links; reject conflicting keys in WORKSPACE.md

## Goal

Pay off the tech debt the review of 0021-links-find-a-document-by-a-key-set-per-folder left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0021.md`; the reviewer answered yes to: introduced.
- ac-2: review-3 of `reviews/0021.md`; the reviewer answered yes to: introduced, own-code.
- ac-3: review-4 of `reviews/0021.md`; the reviewer answered yes to: introduced, own-code.
- ac-4: review-7 of `reviews/0021.md`; the reviewer answered yes to: introduced.
- ac-5: review-8 of `reviews/0021.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: The `--resolver` help of `fmql query`, `fmql update` and `fmql subgraph` (cmd_query.py, cmd_update.py, cmd_subgraph.py) lists `path | uuid | slug | id | key`. New `tests/cli/test_resolver_option.py::test_resolver_help_names_every_resolver` checks each command's help against the resolver registry (`_BY_NAME`); passes.
- ac-2: ADR 0024's Consequences and the README Keys section now say the file-name lookup is workspace-wide, with the example: `other/5.md` (README) or `other/2.md` (ADR) wins over the key for `[[5]]`/`[[2]]` in a document of `spec/`. Pinned by new `tests/test_keys.py::test_file_name_anywhere_in_the_workspace_wins_over_key`; passes.
- ac-3: `read_keys` (config.py) raises `ConfigError` "WORKSPACE.md: fmql.keys has two entries for folder 'spec'" when two entries normalize to one folder; ADR 0024 and README Keys say so. Tests: `test_keys.py::test_two_keys_entries_for_one_folder_are_refused` (`spec`/`spec/` through Workspace, `''`/`.` through read_keys) and `test_frontmatter_wikilink_and_embed_by_key` (`depends_on: ['[[42]]']`, `parent: '[[42]]'` and body `![[42]]` in keyed `spec/` resolve to the spec with id '0042'). Both pass. Dropping the source at `edges.py:109` or `edges.py:61` makes the second test fail (checked by mutating each call site, then restoring).
- ac-4: README: the flag list reads `--resolver {path,uuid,slug,id,key}` (it already did), and the Cypher row reads `path`, `uuid`, `slug`, `id`, or `key`, matching the resolver list under Traversal & resolvers.
- ac-5: New `tests/test_keys.py::test_key_in_the_root_folder`: WORKSPACE.md keys `'.'`, `ws.keys == {'.': 'id'}`, `find_by_key('.', 1)` returns `0001-one.md` (not `spec/0001-nested.md`), and `[[1]]` in `0002-two.md` resolves to it, both through `resolve_wikilink` and as a `mentions` edge. Passes. README Keys notes that the root is the folder `.`.
