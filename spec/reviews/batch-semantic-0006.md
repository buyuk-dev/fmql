---
task: batch-semantic-0006
verdict: approve
updated: 2026-12-18
reviews: 2
reviewed: 3df002e8fe5416fb3c6b56894813279032a91d06
ac:
  - id: review-1
    text: 'Duplicated fixtures in new test files (packages/fmql-semantic/tests/test_litellm_calls.py:37, packages/fmql-semantic/tests/test_query_options.py:34). What is wrong: Both new files define the same `reranker` fixture (a `Recording` around `fake_arerank` patched into litellm) and the same autouse `_env_model` fixture. `test_cli.py` and `test_index_setup.py` repeat `_env_model` too, while conftest already has `embed_model_env`. Both files also build the same five-document workspace by hand. Why it matters: The same setup lives in four files, so a change to it has to be made in each. What to do: Move the shared `Recording`-based `reranker` fixture, and the model-env setup, into conftest or reuse the existing `embed_model_env`. Each test file then keeps only what is specific to it.'
    state: done
    from: review
    checks:
      - introduced
      - simplifies
      - own-code
    class: simplification
    action: fix-now
    round: 1
  - id: review-2
    text: 'Wrong type annotation in test_fmql_names helper (packages/fmql-semantic/tests/test_fmql_names.py:15). What is wrong: `_plugin_modules` is annotated `list[tuple[str, ast.Module]]`, but it returns `Path` objects as the first element. `_module_name` takes `path: Path`. Why it matters: The annotation is wrong, so type checkers and readers are misled. What to do: Annotate it `list[tuple[Path, ast.Module]]`.'
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 3
    class: nit
    action: file
    round: 1
---

# Review of batch-semantic-0006

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report
- review-1: The shared setup moved to `packages/fmql-semantic/tests/conftest.py`: the `Recording`-based `embedder` and `reranker` fixtures, and a `write_notes` fixture that writes `{name: (title, body)}` notes under `ws_root` and returns their packets. The four test files (`test_litellm_calls.py`, `test_query_options.py`, `test_index_setup.py`, `test_cli.py`) dropped their own `_env_model`, `reranker`, `embedder` and hand-built workspaces. They now use the existing `embed_model_env` through `pytestmark = pytest.mark.usefixtures(...)`, plus `write_notes` and `tmp_location`, and keep only their own notes and build helpers. Refactoring turned up a leak: `test_config.py::test_dotenv_layered_between_env_and_options` left `FMQL_EMBEDDING_API_KEY=dotenv-key` in `os.environ`, so the two "no key when unset" tests failed whenever they ran after it, as they do in the full suite. Fixed by giving that test the file's `env_snapshot` fixture, and by adding a `no_connection_env` fixture to `test_litellm_calls.py` that unsets the API base and key. Checked by running `test_config.py::test_dotenv_layered_between_env_and_options` and then the two `test_litellm_calls.py` tests: 2 failed without the fix, 3 passed with it. All 35 tests of the four refactored files, run by node id, pass. `make format` and `ruff check` on the changed test files are clean.
- review-2: `_plugin_modules` in `packages/fmql-semantic/tests/test_fmql_names.py` is now annotated `list[tuple[Path, ast.Module]]`, which matches the `Path` it returns. Both tests in the file pass, run by node id.
