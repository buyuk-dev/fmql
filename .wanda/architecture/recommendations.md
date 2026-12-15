# Recommendations

Written on 2026-12-15 from the maps in this folder (`stack.md`, `architecture.md`, `infrastructure.md`, `tests.md`, `design.md`, `supervision.md`, `documents.md`), the open onboarding specs in `spec/`, and a search of the files git tracks for credentials.

| # | Question | Answer | Specs |
|---|---|---|---|
| 1 | Does the structure need refactoring? | No | none |
| 2 | Does the project need more tests, or a type of test it does not have? | Yes | `0001`–`0007` (coverage), `0018` (filed here) |
| 3 | Does building, running or testing need something an agent does not have? | Yes | `0019` (filed here) |
| 4 | Is the full test run too slow to repeat at every landing? | No | none |
| 5 | Is a format check or a lint missing? | No | none |
| 6 | Are keys or credentials committed in the repository? | No | none |
| 7 | Can a part that needs a person be scripted? | Yes | `0020` (filed here); `0007` covers the viewer |

## 1. Does the structure need refactoring? No

**Finding.** `architecture.md`, the opening section and "Components": the core package splits by job into six components (`docio`, `workspace`, `query`, `cypher`, `search`, `cli`), with `semantic` and `viewer` beside it. "Imports go one way, from the bottom of this list up: `docio` ← `workspace` ← `query` ← `cypher` ← `cli`. `search` sits beside `query`." It names three exceptions, "all lazy imports inside functions" (`query` → `cypher` in `Query.cypher`, `query` → `search` in `Query._execute`, `query` → `cli` in `EditPlan.apply`), plus `workspace`'s `diagnostics.py` importing `typer`. "Conventions" → "Layout and naming" shows one module per concern and one `cmd_*.py` per CLI command.

**Judgement.** Each component has one job and a known place, so a spec can be scoped to a few files. The leaks are few, local and written down. Two of them put the library on top of the CLI: `EditPlan.apply(confirm=True)` calls `fmql.cli._run.confirm_prompt`, which reads `/dev/tty`, and `diagnostics.py` writes to stderr through `typer.echo`. A spec that touches those functions can fix them in place, and nothing planned is blocked by them. A refactor before building would churn the code and buy no spec anything. The project's own task 0024 (rename `Packet` to `Document`) is a planned change of its own, not an onboarding finding.

## 2. Does the project need more tests, or a type of test it does not have? Yes

**Finding: more tests.** `tests.md`, "Undercovered components", names parts of the interface and contracts that no test exercises in six of the seven components: `docio`, `workspace`, `query`, `cypher`, `cli` and `semantic`. `viewer` has "No tests. Nothing in either suite opens or loads `examples/viewer.html`." Only `search` has no gap. The coverage stage filed the specs for these:

- `spec/0001-regression-tests-for-docio.md`
- `spec/0002-regression-tests-for-workspace.md`
- `spec/0003-regression-tests-for-the-query-api.md`
- `spec/0004-regression-tests-for-the-cypher-engine.md`
- `spec/0005-regression-tests-for-the-fmql-cli.md`
- `spec/0006-regression-tests-for-the-semantic-backend.md`
- `spec/0007-regression-tests-for-the-graph-viewer.md`

**Finding: types of test it lacks.** `tests.md`, "Types of tests and where they are": "There are no snapshot-file tests, no property-based tests, no performance tests, no browser tests, and no tests that call a real model (no evals; see "Evals")."

- **Browser tests.** Already covered: `spec/0007-regression-tests-for-the-graph-viewer.md` asks for a headless-browser harness for `examples/viewer.html`.
- **Property-based tests.** Filed: `spec/0018-property-tests-for-document-round-trips.md`. FMQL's edits rest on contracts that hold over every input: byte-exact round trips, the fast and round-trip YAML paths reading the same values, and edits that leave untouched parts alone (`architecture.md`, "Contracts" → "Documents and workspace"). Today these are checked only on hand-picked examples, and the last two code commits (`9695a88`, `f8efead`) fixed bugs in this area.
- **Not filed:**
  - **Evals.** `fmql-semantic`'s retrieval quality can only be judged against a real embedding model, which no agent has (question 3). Once `spec/0019-live-smoke-test-for-the-semantic-backend.md` gives the agents a model, a person can decide whether to add an eval.
  - **Performance tests.** Timings vary from machine to machine and would make a landing flaky.
  - **Snapshot files.** The inline golden-byte tests already do that job.

## 3. Does building, running or testing the project need something an agent does not have? Yes

**Findings.**

- **Testing needs nothing an agent lacks.** `stack.md`, "Commands" → "Test" (test-environment facts): `packages/fmql-semantic/tests/conftest.py` replaces `litellm.aembedding` and `litellm.arerank` with fakes, "so the suite needs no network and no API keys". `tests.md`, "The run": "No service, credential, device or network."
- **Building needs nothing an agent lacks.** `stack.md`, "Commands" → "Build": `uv build --package fmql` and `uv build --package fmql-semantic` work with the installed uv.
- **Running `fmql-semantic` for real needs a model the agents do not have:**
  - `stack.md`, "Commands" → "Run": "`fmql-semantic` … needs `FMQL_EMBEDDING_MODEL` and provider credentials to talk to a real provider."
  - `infrastructure.md`, "A developer's machine": "Running `fmql-semantic` for real needs a model and provider credentials … the repository has no dotenv file and no sample of one."
  - `supervision.md`, "Embedding and rerank providers": every `fmql index --backend semantic` makes a probe call to the model, and on 2026-12-15 the shell held no `FMQL_*` or provider key. The local Ollama server holds no embedding model. The tests never reach a provider, so the shape of real LiteLLM responses and the `api_base`/`api_key` plumbing are never checked.

**Spec filed.** `spec/0019-live-smoke-test-for-the-semantic-backend.md` asks for an opt-in live test and a `make test-live` target that are skipped unless a model is configured. It also asks for `.env` and `.fmql/` in `.gitignore` and a sample `.env.example` that lists variable names only. Its one decision asks a person which model the agents get. The recommended choice is a local Ollama embedding model (`ollama pull nomic-embed-text`, once, by hand), which costs nothing and needs no key.

Releasing to PyPI and acting on GitHub also need a person, but they are not building, running or testing. They are under question 7.

## 4. Is the full test run too slow to repeat at every landing? No

**Finding.** `tests.md`, "How long the run took": `make test` took 14.57 s of wall-clock time (`real 14,57` from `time -p`). Of that, pytest reported 2.98 s for the core suite (1077 tests) and 1.58 s for `fmql-semantic` (57 tests). The remaining ~10 s is spent starting `uv run` and the interpreter.

**How it was judged.** Against the guide of ten minutes per landing, 14.57 s is about 1/40 of the budget. It can be repeated at every landing many times over. `spec/0018` caps what its property tests may add at 10 s.

## 5. Is a format check or a lint missing? No

**Finding.** `stack.md`, "Quick checks":

- **Format check:** `uv run black --check packages/fmql/src packages/fmql/tests packages/fmql-semantic/src packages/fmql-semantic/tests` (black, line length 100).
- **Lint:** `make lint`, which runs `uv run ruff check` (rules `E`, `F`, `W`, `I`) and then the same black check over the four paths.
- Both passed on 2026-12-15 ("black left 141 files unchanged and ruff reported 'All checks passed!'").
- "Wanda IDE settings in `WORKSPACE.md`": `checks` is set, with the black check first and `make lint` second.

The repository has no type checker (`stack.md`, "Development dependencies"). That is neither a format check nor a lint, so no spec was filed for it.

## 6. Are keys or credentials committed in the repository? No

**The search** covered the 265 files git tracks (`git ls-files`, `git grep -I`) and looked for:

- file names: `.env*`, `.pem`, `.key`, `id_rsa`, `.p12`/`.pfx`, `credentials`, `secret`, `.pypirc`, `.netrc`, `.npmrc`;
- private keys (`BEGIN … PRIVATE KEY`);
- cloud and service tokens (`AKIA…`, `ASIA…`, `ghp_…`, `gho_…`, `github_pat_…`, `sk-…`, `sk-ant-…`, `xox…`, `AIza…`, `pypi-…`, `hf_…`);
- assignments of `api_key`, `secret`, `password`, `token` and `auth`, and provider `*_KEY=` variables;
- URLs with embedded credentials and `Bearer` headers;
- `secrets.` in the workflows;
- long literal strings.

`git log --all --diff-filter=A` showed that no env or key file was ever added in the history either.

**What it found, and why none of it is a credential:**

- `packages/fmql-semantic/tests/test_config.py`, lines 33, 59, 65 and 67. Tests of the dotenv parser write the made-up words `dotenv-key`, `foo`, `shell` and `dotenv` as key values into temporary files under `tmp_path`, or set them with the test's own environment snapshot. They name no account and grant nothing.
- `packages/fmql-semantic/README.md`, line 74. `export OPENAI_API_KEY=...` is a placeholder with no value.
- `docs/changelog/0002.md` line 3 and `docs/changelog/0015.md` line 3. The `sk-…` pattern matched inside plan file names (`…-task-curious-…`, `…-task-compressed-…`), not keys.
- `packages/fmql-semantic/src/fmql_semantic/dotenv.py` matched only by name. It is the package's dotenv parser, not an env file.

The workflows reference no `secrets.*`, and publishing uses OIDC trusted publishing (`infrastructure.md`, "Environment variables and secrets"). `.gitignore` lists neither `.env` nor `.fmql/`, so a dotenv file or an index could be committed by mistake later. `spec/0019` adds both.

## 7. Can a part that needs a person be scripted? Yes

**Finding.** `supervision.md` names eight parts. Taking them in turn:

| Part (`supervision.md`) | Scriptable? | Spec |
|---|---|---|
| Releasing `fmql` or `fmql-semantic` to PyPI | **The checks, yes.** "No script, Makefile target or document holds these steps", and the publish workflow "checks almost nothing": no lint, no tests, no check that the tag is on `main`. Checking the version, the CHANGELOG entry and the tag, running lint and tests, and building and installing the wheels can all be one command. Deciding, tagging, pushing and watching stay with a person. | `spec/0020-script-the-checks-before-a-release.md` |
| Pushing to `main` on GitHub | No. Public, in the owner's name. | none |
| Embedding and rerank providers | The run, yes, once a person supplies a model. Judging relevance and paying stay with a person. | `spec/0019` (question 3) |
| GitHub: pull requests, CI, settings | No. Lives on github.com, in the owner's name. | none |
| PyPI: projects and trusted publishers | No. Lives on pypi.org; the shell holds no credential. | none |
| The graph viewer | Loading it and asserting its behaviour, yes. Judging how it looks stays with a person. | `spec/0007` (coverage) |
| The README visuals and hero GIF | Not now. A recording script (a VHS tape, say) would need a recorder that is not installed and a real embedding model for its semantic search. The result is still judged by eye. It can be reconsidered once `spec/0019`'s model is in place. | none |
| The CLI in a real terminal | No. Rich panels, the tqdm bar and the `/dev/tty` prompt are judged by eye. | none |

## Verdict

**The project is ready for `wanda-ide build` as it is.**

- `WORKSPACE.md` sets `test_command: 'make test'` and `checks` (the black check, then `make lint`).
- `make test` passes in 14.57 s with no network, service or credential.
- No credential is committed.

No filed spec has to land first: every onboarding spec has priority 2.

A suggested order for the rest, once a person has read each spec and set it to `todo`:

1. `spec/0020-script-the-checks-before-a-release.md`. `fmql-semantic` 0.1.3 is bumped but not tagged, and `fmql` has unreleased commits, so the next release is near.
2. The coverage specs `spec/0001` to `spec/0006`, then `spec/0018-property-tests-for-document-round-trips.md`. They pin today's behaviour before other specs change the code.
3. The document specs `spec/0008` to `spec/0017` (`0009` after `0008`).
4. `spec/0019-live-smoke-test-for-the-semantic-backend.md`, after `0006` and `0014` and once its model decision is ticked. Then `spec/0007`, once its three decisions are ticked.
