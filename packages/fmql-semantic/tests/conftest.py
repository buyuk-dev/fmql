from __future__ import annotations

import os

# Importing LiteLLM fetches its model price map from the internet unless this is set,
# and it must be set before LiteLLM is first imported, so before anything below.
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"

import sys  # noqa: E402
from pathlib import Path  # noqa: E402

import pytest  # noqa: E402
import typer.rich_utils  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))

from fmql_semantic.storage.connection import probe_extension_support  # noqa: E402

if not probe_extension_support():
    import pytest as _pytest  # noqa

    _pytest.skip(
        "sqlite-vec is not importable or its native extension failed to load. "
        "Install with `pip install sqlite-vec`.",
        allow_module_level=True,
    )

from fakes.provider import Recording, fake_aembedding, fake_arerank  # noqa: E402

from fmql.workspace import Workspace  # noqa: E402


@pytest.fixture(autouse=True)
def _plain_help(monkeypatch):
    """Keep help and error messages plain, whatever the environment.

    Typer styles them when GITHUB_ACTIONS, FORCE_COLOR or PY_COLORS is set, as on CI,
    and its escape codes split option names such as `--fast`. It reads those variables
    once, when it first formats help, so setting them here would come too late: this
    sets what it decided instead.
    """
    monkeypatch.setattr(typer.rich_utils, "FORCE_TERMINAL", False)


@pytest.fixture(autouse=True)
def patch_litellm(monkeypatch):
    import litellm  # type: ignore

    monkeypatch.setattr(litellm, "aembedding", fake_aembedding, raising=False)
    monkeypatch.setattr(litellm, "arerank", fake_arerank, raising=False)
    yield


@pytest.fixture
def tmp_location(tmp_path: Path) -> str:
    return str(tmp_path / "index.db")


@pytest.fixture
def ws_root(tmp_path: Path) -> Path:
    d = tmp_path / "ws"
    d.mkdir()
    return d


@pytest.fixture
def embed_model_env(monkeypatch):
    monkeypatch.setenv("FMQL_EMBEDDING_MODEL", "fake/embed")


@pytest.fixture
def embedder(monkeypatch) -> Recording:
    """Patches litellm.aembedding with the fake, keeping the arguments of each call."""
    import litellm  # type: ignore

    recording = Recording(fake_aembedding)
    monkeypatch.setattr(litellm, "aembedding", recording)
    return recording


@pytest.fixture
def reranker(monkeypatch) -> Recording:
    """Patches litellm.arerank with the fake, keeping the arguments of each call."""
    import litellm  # type: ignore

    recording = Recording(fake_arerank)
    monkeypatch.setattr(litellm, "arerank", recording)
    return recording


@pytest.fixture
def write_notes(ws_root: Path):
    """Writes {name: (title, body)} as notes in ws_root; returns their packets in that order."""

    def write(notes: dict[str, tuple[str, str]]) -> list:
        for name, (title, body) in notes.items():
            (ws_root / name).write_text(f"---\ntitle: {title}\n---\n{body}\n", encoding="utf-8")
        packets = Workspace(ws_root).packets
        return [packets[name] for name in notes]

    return write
