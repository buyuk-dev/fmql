from __future__ import annotations

import pytest

from fmql_semantic import SemanticBackend
from fmql_semantic.fusion import K_RRF

# The documents differ in length, so a reranker can score a document by its length.
DOCS = {
    "a.md": ("Alpha", "alpha common"),
    "b.md": ("Beta", "beta common words"),
    "c.md": ("Gamma", "gamma common words here"),
    "d.md": ("Delta", "delta other"),
    "e.md": ("Epsilon", "epsilon other words"),
}


pytestmark = pytest.mark.usefixtures("embed_model_env")


@pytest.fixture
def index(write_notes, tmp_location) -> tuple[SemanticBackend, str]:
    backend = SemanticBackend()
    backend.build(write_notes(DOCS), tmp_location)
    return backend, tmp_location


def _rerank_by_length(monkeypatch) -> None:
    import litellm  # type: ignore

    async def arerank(*, documents, **kwargs):
        results = [{"index": i, "relevance_score": float(len(d))} for i, d in enumerate(documents)]
        return {"results": results}

    monkeypatch.setattr(litellm, "arerank", arerank)


@pytest.mark.parametrize("mode", ["sparse_only", "dense_only"])
def test_fetch_k_below_k_caps_the_hits(index, mode):
    backend, location = index

    assert len(backend.query("common", location, k=10, options={mode: True})) > 2
    hits = backend.query("common", location, k=10, options={mode: True, "fetch_k": 2})

    assert len(hits) == 2


@pytest.mark.parametrize("options", [{"dense_only": True}, {}])
def test_k_above_the_sqlite_vec_limit_still_returns_hits(index, options):
    # k * 4 candidates exceed sqlite-vec's cap of 4096 on a knn query.
    backend, location = index

    hits = backend.query("common", location, k=1025, options=options)

    assert len(hits) == len(DOCS)


def test_reranker_top_n_caps_the_documents_sent_to_the_reranker(index, reranker):
    backend, location = index

    backend.query(
        "common", location, k=10, options={"reranker_model": "fake/rerank", "reranker_top_n": 3}
    )

    assert len(reranker.calls[0]["documents"]) == 3


def test_reranked_query_returns_at_most_reranker_top_n_hits(index, reranker):
    backend, location = index

    hits = backend.query(
        "common", location, k=10, options={"reranker_model": "fake/rerank", "reranker_top_n": 3}
    )

    assert len(hits) == 3


def test_hybrid_scores_are_reciprocal_rank_fusion(index):
    backend, location = index
    dense = backend.query("common", location, k=10, options={"dense_only": True})
    sparse = backend.query("common", location, k=10, options={"sparse_only": True})
    assert {h.packet_id for h in sparse} < {h.packet_id for h in dense}

    expected: dict[str, float] = {}
    for hits in (dense, sparse):
        for rank, hit in enumerate(hits, start=1):
            expected[hit.packet_id] = expected.get(hit.packet_id, 0.0) + 1 / (60 + rank)
    assert K_RRF == 60

    hybrid = backend.query("common", location, k=10)

    assert {h.packet_id: h.score for h in hybrid} == pytest.approx(expected)
    assert [h.score for h in hybrid] == sorted((h.score for h in hybrid), reverse=True)


def test_reranked_scores_are_the_rerankers_own(index, monkeypatch):
    _rerank_by_length(monkeypatch)
    backend, location = index

    hits = backend.query("common", location, k=10, options={"reranker_model": "fake/rerank"})

    lengths = {name: len(f"{title}\n\n{body}") for name, (title, body) in DOCS.items()}
    assert len(hits) == len(DOCS)
    assert {h.packet_id: h.score for h in hits} == {n: float(v) for n, v in lengths.items()}
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


def test_dense_only_scores_are_the_negated_distance(index):
    backend, location = index
    query = f"{DOCS['a.md'][0]}\n\n{DOCS['a.md'][1]}"  # the text of a.md: distance 0

    hits = backend.query(query, location, k=10, options={"dense_only": True})

    scores = [h.score for h in hits]
    assert hits[0].packet_id == "a.md"
    assert scores[0] == pytest.approx(0.0, abs=1e-6)
    assert all(s < 0 for s in scores[1:])
    assert scores == sorted(scores, reverse=True)


def test_sparse_only_scores_are_the_negated_bm25_score(index):
    backend, location = index

    hits = backend.query("common", location, k=10, options={"sparse_only": True})

    scores = [h.score for h in hits]
    assert {h.packet_id for h in hits} == {"a.md", "b.md", "c.md"}
    assert all(s > 0 for s in scores)
    assert scores == sorted(scores, reverse=True)


@pytest.mark.parametrize(
    "options", [{}, {"dense_only": True}, {"sparse_only": True}, {"reranker_model": "fake/rerank"}]
)
def test_no_hit_has_a_snippet(index, options):
    backend, location = index

    hits = backend.query("common", location, k=10, options=options)

    assert hits
    assert all(h.snippet is None for h in hits)
