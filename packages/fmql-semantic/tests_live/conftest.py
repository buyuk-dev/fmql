"""Live tests: they call a real embedding model, so they run only on request.

They sit outside the package's `testpaths`, so `make test` and CI never collect them, and
outside `tests/`, so the fakes of `tests/conftest.py` never replace the model. Each runs
only when `FMQL_LIVE_TESTS=1` is set and an embedding model is configured. Both are read
from the environment, then from `packages/fmql-semantic/.env` (see `.env.example`); a
variable set in the environment wins.
"""

from __future__ import annotations

import os

# Importing LiteLLM fetches its model price map from the internet unless this is set,
# and it must be set before LiteLLM is first imported, so before anything below.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from fmql_semantic.dotenv import load_dotenv  # noqa: E402

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def _dotenv() -> dict[str, str]:
    if not ENV_FILE.is_file():
        return {}
    return {key: value for key, value in load_dotenv(ENV_FILE).items() if value}


def _missing() -> list[str]:
    missing = []
    if os.environ.get("FMQL_LIVE_TESTS") != "1":
        missing.append("FMQL_LIVE_TESTS=1")
    if not os.environ.get("FMQL_EMBEDDING_MODEL"):
        missing.append("an embedding model in FMQL_EMBEDDING_MODEL (e.g. ollama/nomic-embed-text)")
    return missing


@pytest.fixture(autouse=True)
def live_env(monkeypatch):
    """Adds the settings of the package's .env to the environment, or skips the test."""
    for key, value in _dotenv().items():
        if not os.environ.get(key):
            monkeypatch.setenv(key, value)
    missing = _missing()
    if missing:
        pytest.skip(f"live test needs {' and '.join(missing)}, in the environment or in {ENV_FILE}")
