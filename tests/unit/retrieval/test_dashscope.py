import json

import httpx
import pytest
from pydantic import SecretStr

from decision_agent.config import Settings
from decision_agent.exceptions import (
    EmbeddingDimensionError,
    EmbeddingInferenceError,
    RerankerInferenceError,
)
from decision_agent.retrieval.dashscope import DashScopeEmbeddingProvider, DashScopeReranker
from decision_agent.retrieval.factory import _default_production_retrieval_dependencies
from decision_agent.retrieval.reranking import RerankCandidate


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        retrieval_provider="dashscope",
        dashscope_api_key=SecretStr("fixture-credential"),
        embedding_model_name="text-embedding-v4",
        embedding_dimension=2,
        milvus_dimension=2,
        reranker_model_name="gte-rerank-v2",
        reranker_batch_size=2,
    )


def test_production_factory_selects_both_remote_adapters(settings):
    factory = _default_production_retrieval_dependencies()
    assert isinstance(factory.embedding_provider_factory(settings), DashScopeEmbeddingProvider)
    assert isinstance(factory.reranker_factory(settings), DashScopeReranker)


async def test_embedding_batches_and_reorders_before_matching_text(settings):
    sent = []

    def respond(request: httpx.Request):
        body = json.loads(request.content)
        assert request.url.path.endswith("/embeddings")
        assert request.headers["Authorization"] == "Bearer fixture-credential"
        assert body["model"] == "text-embedding-v4"
        assert body["dimensions"] == 2
        batch = body["input"]
        sent.append(batch)
        rows = [{"index": i, "embedding": [1.0, float(x)]} for i, x in enumerate(batch)]
        return httpx.Response(200, json={"data": rows[::-1]})

    adapter = DashScopeEmbeddingProvider(settings, transport=httpx.MockTransport(respond))
    texts = list(map(str, range(12)))
    actual = await adapter.embed_documents(texts)
    assert [v[1] / v[0] for v in actual] == pytest.approx(list(range(12)))
    assert await adapter.embed_query("0") == [1.0, 0.0]
    assert sent == [texts[:10], texts[10:], ["0"]]


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([{"index": 1, "embedding": [1, 0]}], EmbeddingInferenceError),
        ([{"index": 0, "embedding": [1]}], EmbeddingDimensionError),
        ([{"index": 0, "embedding": [0, 0]}], EmbeddingInferenceError),
    ],
)
async def test_invalid_embeddings_cannot_be_indexed(settings, rows, expected):
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json={"data": rows}))
    adapter = DashScopeEmbeddingProvider(settings, transport=transport)
    with pytest.raises(expected):
        await adapter.embed_query("question")


def candidates():
    return [
        RerankCandidate(
            document_id="policy",
            candidate_id=f"child-{i}",
            content=f"clause {i}",
            upstream_rank=i,
            metadata={"source": "local only"},
        )
        for i in range(1, 4)
    ]


async def test_reranker_returns_local_evidence_in_global_score_order(settings):
    def respond(request: httpx.Request):
        body = json.loads(request.content)
        assert request.url.path.endswith("/text-rerank/text-rerank")
        docs = body["input"]["documents"]
        assert body["model"] == "gte-rerank-v2"
        assert body["input"]["query"] == "which clause?"
        assert body["parameters"] == {"top_n": len(docs), "return_documents": False}
        assert "local only" not in request.content.decode()
        scores = [{"index": i, "relevance_score": int(x[-1]) / 10} for i, x in enumerate(docs)]
        return httpx.Response(200, json={"output": {"results": scores[::-1]}})

    adapter = DashScopeReranker(settings, transport=httpx.MockTransport(respond))
    results = await adapter.rerank("which clause?", candidates(), top_k=2)
    assert [r.candidate_id for r in results] == ["child-3", "child-2"]
    assert [r.final_rank for r in results] == [1, 2]
    assert all(r.metadata == {"source": "local only"} for r in results)


async def test_reranker_rejects_duplicate_indices(settings):
    rows = [{"index": 0, "relevance_score": 0.1}] * 2
    transport = httpx.MockTransport(
        lambda _: httpx.Response(200, json={"output": {"results": rows}})
    )
    adapter = DashScopeReranker(settings, transport=transport)
    with pytest.raises(RerankerInferenceError, match="indices"):
        await adapter.rerank("question", candidates())


async def test_remote_error_does_not_include_payload(settings):
    transport = httpx.MockTransport(lambda _: httpx.Response(401, text="private request text"))
    adapter = DashScopeReranker(settings, transport=transport)
    with pytest.raises(RerankerInferenceError, match=r"^DashScope returned HTTP 401$"):
        await adapter.rerank("question", candidates())
