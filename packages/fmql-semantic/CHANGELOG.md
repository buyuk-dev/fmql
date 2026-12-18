# Changelog

All notable changes to this package will be documented in this file.

## [0.1.3] - 2026-12-18

### Changed

- Requires `fmql` 0.3.0 or later (was 0.2 or later). The plugin was only tried on fmql 0.3.0 and later, so older versions were declared but never tested. It no longer needs anything added to fmql after the 0.3.0 release (it defines its own `ConfigError`). A plugin install with an older `fmql` now upgrades it.
- Switched the SQLite backend from stdlib `sqlite3` to [`apsw`](https://github.com/rogerbinns/apsw). apsw ships pre-built wheels (macOS x86_64+arm64, Linux, Windows) linked against its own SQLite with `enable_load_extension()` always supported, removing the install caveat that excluded macOS system Python and many minimum-build Linux distro Pythons. A narrow compatibility shim (`fmql_semantic._sqlite`) keeps the rest of the code sqlite3-shaped. On-disk index format is unchanged; existing indexes remain readable.

### Fixed

- Semantic search no longer fails with `k value in knn query too large` when it asks for more than 4096 candidates, which sqlite-vec refuses. That happened on `fmql search -k` above 1024, and on `fmql query --search ... --index` with the semantic backend in any workspace of more than 1024 files. Dense search now asks for at most 4096.
- `fmql search --backend semantic --index <file>` with a file that does not exist prints one `error:` line naming the file and exits with code 2, in place of a traceback.

### Removed

- The "Python build must support loadable-extension `sqlite3`" install caveat from the README, plus the macOS + pyenv rebuild workaround. Both are obsolete now that apsw guarantees the loader.

### Documentation

- The README and `docs/fmql-semantic.md` are corrected where they disagreed with the CLI, such as how to build an index and the defaults of `-w` and `--index`. The design doc states the 4096 cap on candidates.

## [0.1.2] - 2026-04-21

### Fixed

- `fmql_semantic.__version__` now reports the installed package version instead of a hand-maintained literal that had drifted (0.1.1 shipped still reporting `0.1.0`). Since this version string is baked into index metadata via `backend.py` and `storage/writer.py`, stale values previously ended up on disk. `__version__` is now derived from `importlib.metadata.version("fmql-semantic")`.

## [0.1.1] - 2026-04-21

### Changed

- `--option env=PATH` now publishes every key from the dotenv file to `os.environ` (via `setdefault`) so LiteLLM provider credentials (`OPENAI_API_KEY`, `AZURE_API_*`, …) are picked up. `FMQL_*` keys still drive the typed config; existing shell env vars are never overridden.

### Fixed

- Suppress a benign `RuntimeWarning: coroutine '…' was never awaited` emitted at interpreter shutdown by LiteLLM's `LoggingWorker`. A narrow `warnings.filterwarnings` entry (matched by message, category, and originating module) silences the noise without masking unrelated warnings.

## [0.1.0] - 2026-04-17

### Added

- Hybrid-retrieval `semantic` backend registered via the `fmql.search_index` entry point.
- Dense embeddings through LiteLLM (`litellm.aembedding`) stored in `sqlite-vec` virtual tables with DDL-pinned dimensions.
- Sparse BM25 retrieval via SQLite FTS5 (`unicode61 remove_diacritics 2` tokenizer).
- Reciprocal Rank Fusion (k=60) combining dense + sparse rankings.
- Optional cross-encoder reranking via `litellm.arerank` with soft-fail fallback to RRF.
- Query modes: hybrid (default), `dense_only`, `sparse_only`, `no_rerank`.
- Incremental indexing keyed on content hash; deletions reconciled on rebuild.
- Model pinning in index metadata; mismatches refuse to build without `--force`.
- Format-version gate (`FORMAT_VERSION = 1`) raises `IndexVersionError` on incompatible indexes.
- Config resolution: `--option KEY=VALUE` > dotenv (`--option env=path`) > `FMQL_*` env > defaults.
- Optional `progress` extra adds `tqdm` progress bars.
