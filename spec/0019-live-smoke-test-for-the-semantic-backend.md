---
id: '0019'
title: Live smoke test for the semantic backend
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: [0006-regression-tests-for-the-semantic-backend, 0014-align-docs-fmql-semantic-md-with-the-code]
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'A `live` marker is registered in `packages/fmql-semantic/pyproject.toml`; the live tests are in `packages/fmql-semantic/tests/live/`; the autouse fixture `patch_litellm` in `packages/fmql-semantic/tests/conftest.py` leaves tests marked `live` unpatched, and every other test is patched with the fakes as today.'
    state: open
  - id: ac-2
    text: 'The live tests run only when `FMQL_LIVE_TESTS=1` is set and an embedding model is configured (`FMQL_EMBEDDING_MODEL`, read from the environment or from a dotenv file outside the repository named by `FMQL_LIVE_ENV`); otherwise each is skipped with a reason that names what is missing, so that `make test` and CI never call a provider.'
    state: open
  - id: ac-3
    text: 'A live test writes a small workspace under `tmp_path` whose documents are on clearly different topics, runs `fmql index --backend semantic -w <ws>` through `CliRunner` (`fmql.cli.main.app`), and asserts exit 0, the five text lines, and an `embedding_dim` above 0 in the backend''s `info(location)`; then a hybrid search and a dense-only search (`--option dense_only=true`) for text close to one document both return that document first.'
    state: open
  - id: ac-4
    text: 'When `FMQL_RERANKER_MODEL` is set as well, a live test runs a reranked search and asserts that it returns hits and that `fmql_semantic.reranker` logs no fallback warning; without a reranker model, that test is skipped with a reason.'
    state: open
  - id: ac-5
    text: 'A `make test-live` target runs the live tests from the repository root with `FMQL_LIVE_TESTS=1` set, and `make help` lists it; `make test` runs what it runs today.'
    state: open
  - id: ac-6
    text: '`.gitignore` lists `.env` and `.fmql/`, and `packages/fmql-semantic/.env.example` lists, with empty values and a comment each, the variables the live tests read (`FMQL_LIVE_TESTS`, `FMQL_EMBEDDING_MODEL`, `FMQL_EMBEDDING_API_BASE`, `FMQL_EMBEDDING_API_KEY`, `FMQL_RERANKER_MODEL`); no key or other credential is committed.'
    state: open
  - id: ac-7
    text: 'The "Testing" section of `docs/fmql-semantic.md` and the `fmql-semantic` README say how to run the live tests and what they need; `make lint` and `make test` pass.'
    state: open
---

# Live smoke test for the semantic backend

## Goal

Give `fmql-semantic` an opt-in test against a real embedding model, run with one command once a person has provided the model, so that an agent can check the LiteLLM contract and a real index and search end to end.

## Notes

- Why: building, running and testing need nothing an agent lacks, except running `fmql-semantic` for real. `.wanda/architecture/supervision.md`, "Embedding and rerank providers": `fmql index --backend semantic` makes a probe call to the embedding model before it opens the index; the repository holds no credential, no dotenv file and no sample of one; on 2026-12-15 the shell had no `FMQL_*`, provider key or `LITELLM_*` variable; an Ollama server answers on `localhost:11434` but holds only two generative models (`gemma4`, `jedi-7b`) and none of the embedding models the README names. The tests never reach a provider, so the shape of real LiteLLM responses, the `api_base`/`api_key` plumbing and rerank against a real model are never checked (`.wanda/architecture/tests.md`, "Evals"; `architecture.md`, "What could not be determined" → "Real providers").
- The fakes: `packages/fmql-semantic/tests/conftest.py` has the autouse fixture `patch_litellm`, which sets `litellm.aembedding` and `litellm.arerank` to `fake_aembedding` and `fake_arerank` from `tests/fakes/provider.py`. The conftest also skips the whole suite when sqlite-vec cannot load. A live test can opt out with `request.node.get_closest_marker("live")` inside `patch_litellm`.
- Configuration (`packages/fmql-semantic/src/fmql_semantic/config.py`): environment first, then a dotenv file passed with `--option env=PATH`, then the other `--option` keys; dotenv keys are copied into `os.environ` with `setdefault`. Provider variables LiteLLM reads: `OPENAI_API_KEY`, `VOYAGE_API_KEY`, `COHERE_API_KEY`, `OLLAMA_API_BASE` (`packages/fmql-semantic/README.md`).
- What `fmql index` prints and stores: five text lines (`indexed N packet(s)`, `skipped …`, `removed …`, `elapsed …s`, `location …`); the `meta` table holds `embedding_model` and `embedding_dim` (`architecture.md`, "Contracts" → "`semantic` ↔ disk"). Rerank failures fall back to RRF with a warning on the logger `fmql_semantic.reranker`, unless `rerank_required` is set.
- Order: `spec/0006-regression-tests-for-the-semantic-backend.md` changes the same conftest (it sets `LITELLM_LOCAL_MODEL_COST_MAP=True` before LiteLLM is imported and wraps the fakes in recorders), and `spec/0014-align-docs-fmql-semantic-md-with-the-code.md` (ac-7) rewrites the "Testing" section of `docs/fmql-semantic.md` to say that there are no live smoke tests; this spec lands after both and updates that section. `docs/fmql-semantic.md` once planned live smoke tests behind `FMQL_LIVE_TESTS=1`, which nothing reads today.
- `.gitignore` lists neither `.env` nor `.fmql/` today (`infrastructure.md`); running the backend with `-w .` at the repository root would write `.fmql/semantic.db` there.
- Never write a real key, a paid account's URL or a model output into the repository. Live tests use `tmp_path` workspaces only.
- CI (`.github/workflows/ci.yml`) references no secrets and should stay that way: the live tests are skipped there.
- Rerank has no local route in the README (Cohere and Voyage only), so ac-4 stays skipped unless a person supplies a reranker.

## Decisions

- [ ] Which embedding model the agents' live runs use: (a) a local Ollama embedding model: a person runs `ollama pull nomic-embed-text` once on this machine, and the live runs use `FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text` with `FMQL_EMBEDDING_API_BASE=http://localhost:11434` (recommended: no key and no cost, and the Ollama server is already running); or (b) a provider key (OpenAI or Voyage) put in the agents' environment or in a dotenv file outside the repository, billed to that account.
