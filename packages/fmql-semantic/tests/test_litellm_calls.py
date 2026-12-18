from __future__ import annotations

import pytest

from fmql_semantic import SemanticBackend
from fmql_semantic.config import Config
from fmql_semantic.reranker import rerank

PROBE_TEXT = "fmql semantic dimension probe"
MODEL = "fake/embed"  # set by the embed_model_env fixture
API_BASE = "http://embeddings.invalid/v1"
API_KEY = "sk-made-up-key"
DOCS = {
    "a.md": ("Alpha", "alpha common words"),
    "b.md": ("Beta", "beta common words"),
    "c.md": ("Gamma", "gamma common words"),
    "d.md": ("Delta", "delta other words"),
    "e.md": ("Epsilon", "epsilon other words"),
}
CONNECTION = {"api_base": API_BASE, "api_key": API_KEY}


pytestmark = pytest.mark.usefixtures("embed_model_env", "no_connection_env")


@pytest.fixture
def no_connection_env(monkeypatch):
    """Unsets the API base and key, which the shell or a loaded .env file may have set."""
    monkeypatch.delenv("FMQL_EMBEDDING_API_BASE", raising=False)
    monkeypatch.delenv("FMQL_EMBEDDING_API_KEY", raising=False)


@pytest.fixture
def build(write_notes, tmp_location):
    """Builds an index of DOCS; returns the backend and the index location."""

    def build(options: dict | None = None) -> tuple[SemanticBackend, str]:
        backend = SemanticBackend()
        backend.build(write_notes(DOCS), tmp_location, options=options)
        return backend, tmp_location

    return build


def _document(name: str) -> str:
    title, body = DOCS[name]
    return f"{title}\n\n{body}"


def _use_connection_from_env(monkeypatch) -> None:
    monkeypatch.setenv("FMQL_EMBEDDING_API_BASE", API_BASE)
    monkeypatch.setenv("FMQL_EMBEDDING_API_KEY", API_KEY)


@pytest.mark.parametrize("source", ["options", "env"])
def test_build_probes_once_then_embeds_in_batches(build, monkeypatch, embedder, source):
    options = {"batch_size": 2, "concurrency": 1}
    if source == "options":
        options.update(CONNECTION)
    else:
        _use_connection_from_env(monkeypatch)

    build(options)

    inputs = [call["input"] for call in embedder.calls]
    assert inputs == [
        [PROBE_TEXT],
        [_document("a.md"), _document("b.md")],
        [_document("c.md"), _document("d.md")],
        [_document("e.md")],
    ]
    for call in embedder.calls:
        assert call["model"] == MODEL
        assert call["api_base"] == API_BASE
        assert call["api_key"] == API_KEY


def test_build_sends_no_api_base_or_key_when_unset(build, embedder):
    build()

    assert embedder.calls
    for call in embedder.calls:
        assert "api_base" not in call
        assert "api_key" not in call


@pytest.mark.parametrize("source", ["options", "env"])
def test_query_embeds_its_text_with_api_base_and_key(build, monkeypatch, embedder, source):
    backend, location = build()
    options: dict = {}
    if source == "options":
        options.update(CONNECTION)
    else:
        _use_connection_from_env(monkeypatch)
    embedder.calls.clear()

    backend.query("alpha", location, options=options)

    assert len(embedder.calls) == 1
    call = embedder.calls[0]
    assert call["input"] == ["alpha"]
    assert call["model"] == MODEL
    assert call["api_base"] == API_BASE
    assert call["api_key"] == API_KEY


def test_reranker_gets_the_best_candidates_in_fused_order(build, reranker):
    backend, location = build()
    fused = backend.query(
        "common", location, k=10, options={"reranker_model": "fake/rerank", "no_rerank": True}
    )
    assert not reranker.calls
    best = [hit.packet_id for hit in fused][:3]

    backend.query(
        "common", location, k=10, options={"reranker_model": "fake/rerank", "reranker_top_n": 3}
    )

    assert len(reranker.calls) == 1
    call = reranker.calls[0]
    assert call["model"] == "fake/rerank"
    assert call["query"] == "common"
    assert call["top_n"] == 3
    assert call["documents"] == [_document(name) for name in best]


def test_reranker_gets_api_base_and_key_when_set(build, reranker):
    backend, location = build()

    backend.query("common", location, options={"reranker_model": "fake/rerank", **CONNECTION})

    call = reranker.calls[0]
    assert call["api_base"] == API_BASE
    assert call["api_key"] == API_KEY


def test_reranker_gets_neither_when_they_are_not_set(build, reranker):
    backend, location = build()

    backend.query("common", location, options={"reranker_model": "fake/rerank"})

    call = reranker.calls[0]
    assert "api_base" not in call
    assert "api_key" not in call


def _rerank_with(monkeypatch, results: list[dict]) -> list[tuple[int, float]] | None:
    import litellm  # type: ignore

    async def arerank(**kwargs):
        return {"results": results}

    monkeypatch.setattr(litellm, "arerank", arerank)
    return rerank("q", ["first", "second"], cfg=Config(reranker_model="fake/rerank"))


def test_rerank_result_with_score_but_no_relevance_score_is_ordered_by_score(monkeypatch):
    ordering = _rerank_with(monkeypatch, [{"index": 0, "score": 0.25}, {"index": 1, "score": 0.75}])

    assert ordering == [(1, 0.75), (0, 0.25)]


def test_rerank_result_with_neither_score_scores_zero(monkeypatch):
    ordering = _rerank_with(monkeypatch, [{"index": 0}, {"index": 1, "relevance_score": 0.5}])

    assert ordering == [(1, 0.5), (0, 0.0)]
