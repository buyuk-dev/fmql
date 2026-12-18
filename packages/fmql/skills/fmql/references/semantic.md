# Semantic search

The `fmql-semantic` package adds a `semantic` search backend to fmql. It finds files by meaning, so "quarterly planning" can find a note called "Q2 strategy session". It mixes two retrievers: dense search over embeddings, which finds meaning, and BM25 keyword search, which keeps exact words and names in play.

## When to use it

Use semantic search rather than grep when the user asks for files about a topic or an idea, when the words they use may not be in the files, or when the hits feed an LLM and only the few most relevant count.

Use grep, the default backend of `fmql search`, for a string, a name or an error code that you know is in the files. Use `fmql query` for anything a frontmatter field answers.

## Setup

- `fmql list-backends` must list `semantic`. If it does not, install `fmql-semantic` into the environment that runs fmql.
- The backend calls an embedding model through LiteLLM. It needs the model's name, in `FMQL_EMBEDDING_MODEL` (such as `openai/text-embedding-3-small` or `ollama/nomic-embed-text`), and the provider's usual key variable, such as `OPENAI_API_KEY`.
- **Ask the user before the first index** if they have not chosen a model, or the key is not set. Indexing sends the text of every file to the provider, and costs money.
- **Ask the user before the first index of a large vault**, of thousands of files or long bodies, even when the model and key are set. Tell them how many files `fmql describe` counts.

## Index, then search

```bash
fmql index --backend semantic -w ./notes
fmql search "quarterly planning" --backend semantic -w ./notes -k 10
```

The index is one SQLite file, `<workspace>/.fmql/semantic.db`, unless `--out` on `fmql index` and `--index` on `fmql search` name another. Keep `.fmql/` out of git.

- Indexing again embeds only the files whose text changed. An interrupted build can be run again.
- **Each build keeps only the files of that run** and deletes every other file from the index, as its `removed N packet(s)` line reports. So `--filter` on an existing index removes the embeddings of the files it leaves out, and they cost money to make again. Pass the same `--filter` on every build of an index, or none at all.
- The index remembers its embedding model. A build or a search with another model fails, with an error that names both. `--force` rebuilds from scratch and embeds every file again, so ask the user first.
- Each file is embedded as the first of its `title`, `summary` and `name` fields that has a value, then its body. `--field` picks other fields. Other frontmatter is not embedded: filter on it with Cypher.
- Text longer than `max_tokens` is cut at the end, with a warning. The cut counts characters, at 4 to a token, not real tokens.
- `--filter` indexes only the files a Cypher query returns, and drops the rest from the index:

```bash
fmql index --backend semantic -w ./notes --filter 'MATCH (t) WHERE t.type = "note" RETURN t'
```

## Settings

The backend's settings are `--option KEY=VALUE` keys of `fmql index` and `fmql search`, and `--help` does not name them. Repeat `--option` for each key. Most keys have an environment variable. An `--option` key wins over its variable. `--option env=PATH` loads a dotenv file: its `FMQL_*` variables from the table win over the environment, but any other variable in it, such as `OPENAI_API_KEY`, is used only when the environment does not set it. To make a dotenv key win over the shell's, put it in `FMQL_EMBEDDING_API_KEY`.

| Key | Variable | Commands | Default | What it does |
|---|---|---|---|---|
| `model` | `FMQL_EMBEDDING_MODEL` | index, search | none | LiteLLM embedding model |
| `api_base` | `FMQL_EMBEDDING_API_BASE` | index, search | none | provider URL, such as a local Ollama. The reranker call gets it too |
| `api_key` | `FMQL_EMBEDDING_API_KEY` | index, search | none | key, if not in the provider's own variable. The reranker call gets it too |
| `env` | | index, search | none | dotenv file to load |
| `batch_size` | `FMQL_EMBEDDING_BATCH_SIZE` | index | 100 | texts per embedding call |
| `concurrency` | `FMQL_EMBEDDING_CONCURRENCY` | index | 4 | embedding calls at once |
| `max_tokens` | `FMQL_EMBEDDING_MAX_TOKENS` | index | 8000 | longest text embedded, counted as 4 characters a token |
| `fields` | | index | `title,summary,name` | the same as `--field`, comma-separated |
| `force` | | index | false | the same as `--force` |
| `reranker_model` | `FMQL_RERANKER_MODEL` | search | none | LiteLLM rerank model; setting it turns reranking on |
| `reranker_top_n` | `FMQL_RERANKER_TOP_N` | search | 50 | how many fused candidates the reranker sorts, and the most hits a reranked search returns |
| `no_rerank` | | search | false | skip reranking |
| `rerank_required` | | search | false | fail when the rerank call fails |
| `dense_only` | | search | false | embeddings only. Not with `sparse_only`: both together is an error |
| `sparse_only` | | search | false | BM25 only, with no embedding call. Not with `dense_only` |
| `fetch_k` | | search | 4 × `-k`, at least 50 | candidates each retriever returns |

## How search ranks

| Mode | How | Score |
|---|---|---|
| hybrid, the default | dense and BM25 results, fused by reciprocal rank fusion (k = 60) | the fused score, from 0 to about 0.033 |
| reranked | hybrid, then the top `reranker_top_n` re-sorted by the reranker, and the rest dropped | the reranker's score |
| `dense_only=true` | embeddings, by sqlite-vec | the negated L2 distance: nearer 0 is closer |
| `sparse_only=true` | BM25, by SQLite FTS5 | the negated BM25 score: higher is better |

- Use scores to order hits, never as a threshold: their scale changes with the mode, the model and the workspace.
- A semantic hit has no snippet: in `--format json` its `snippet` is null. Read the file for its text.
- `sparse_only=true` makes no embedding call, so it needs no model and no key. `dense_only=true` still embeds the query.

## Reranking

Setting a reranker model, with `--option reranker_model=...` or `FMQL_RERANKER_MODEL`, turns reranking on for every hybrid search. A reranked search returns at most `reranker_top_n` hits, 50 by default, whatever `-k` asks for: for more, raise `reranker_top_n` too. Nothing else forces it: there is no flag or key that turns it on without a model. `no_rerank=true` turns it off for one search, and `dense_only` and `sparse_only` searches are never reranked. If the rerank call fails, the search warns and returns the fused order; `rerank_required=true` makes that an error.

The reranker is sent `api_base` and `api_key` too, the embedding model's, so a reranker on another provider needs its key in that provider's own variable and no `api_base` or `api_key` set, or it gets the wrong ones.

Reranking helps when only the top few hits are used. It costs one more call per search.

```bash
fmql search "token refresh edge case" --backend semantic -w ./notes -k 5 --option reranker_model=cohere/rerank-english-v3.0
fmql search "OAuth2RefreshToken" --backend semantic -w ./notes --option sparse_only=true -k 20
```

## With other commands

`fmql search` keeps 10 hits unless `-k` says more, so a pipe from it carries at most 10 files. Pass the top hits on with `fmql search -k N --format paths` and a pipe. Do not use `fmql query --search ... --index semantic` to narrow a query. It asks the backend for as many hits as the workspace has files, so:

- dense search ranks every file, so a hybrid or `dense_only` search keeps every result;
- with a reranker model, it keeps only the results among the `reranker_top_n` files the reranker ranks highest;
- on a workspace of more than 1024 files, it fails with the error `k value in knn query too large`. So does `fmql search` with `-k` above 1024, unless `sparse_only=true`.

Read the hits' frontmatter: `fmql query -` reads packet ids from stdin in place of a query.

```bash
fmql search "migration strategy" --backend semantic -w ./notes -k 10 --format paths | fmql query - -w ./notes --format json
```

Edit the hits: pipe their ids into `fmql update` with `-`, where the MATCH and WHERE can filter them further. Preview first, as for every edit.

```bash
fmql search "migration strategy" --backend semantic -w ./notes -k 5 --format paths | fmql update 'MATCH (t) WHERE t.type = "note" SET t.topic = "migration"' - -w ./notes --dry-run
```

To feed hits to an LLM, `--format json` gives each hit's id and score in rank order; read the files for their text.
