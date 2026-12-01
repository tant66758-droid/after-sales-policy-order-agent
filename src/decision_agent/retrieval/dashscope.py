"""DashScope embedding and reranking services for the formal retrieval pipeline."""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import TypeVar

import httpx
from pydantic import BaseModel, FiniteFloat, SecretStr, StrictInt

from decision_agent.config import Settings
from decision_agent.exceptions import (
    ConfigurationError,
    DecisionAgentError,
    EmbeddingDimensionError,
    EmbeddingInferenceError,
    RerankerInferenceError,
    RetrievalValidationError,
)
from decision_agent.retrieval.reranking import (
    RerankCandidate,
    RerankedResult,
    rank_scored_candidates,
    validate_rerank_request,
)


class _IndexedResult(BaseModel):
    index: StrictInt


class _Embedding(_IndexedResult):
    embedding: list[FiniteFloat]


class _EmbeddingResponse(BaseModel):
    data: list[_Embedding]


class _Relevance(_IndexedResult):
    relevance_score: FiniteFloat


class _RerankOutput(BaseModel):
    results: list[_Relevance]


class _RerankResponse(BaseModel):
    output: _RerankOutput


_Result = TypeVar("_Result", bound=_IndexedResult)
_Response = TypeVar("_Response", bound=BaseModel)


def _input_order(rows: list[_Result], count: int, error: type[DecisionAgentError]) -> list[_Result]:
    rows = sorted(rows, key=lambda row: row.index)
    if [row.index for row in rows] != list(range(count)):
        raise error("DashScope result indices do not match the request")
    return rows


class _DashScopeEndpoint:
    def __init__(
        self,
        url: str,
        key: SecretStr | None,
        timeout: float,
        transport: httpx.AsyncBaseTransport | None,
    ) -> None:
        if key is None:
            raise ConfigurationError("DashScope retrieval requires an API key")
        self.url = url
        self.key = key
        self.timeout = timeout
        self.transport = transport

    def open(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            headers={"Authorization": f"Bearer {self.key.get_secret_value()}"},
            timeout=self.timeout,
            follow_redirects=False,
            transport=self.transport,
        )

    async def post(
        self,
        client: httpx.AsyncClient,
        payload: dict[str, object],
        response_type: type[_Response],
        error: type[DecisionAgentError],
    ) -> _Response:
        try:
            response = await client.post(self.url, json=payload)
            response.raise_for_status()
            return response_type.model_validate_json(response.content, strict=True)
        except httpx.HTTPStatusError as exc:
            raise error(f"DashScope returned HTTP {exc.response.status_code}") from None
        except (httpx.RequestError, ValueError):
            raise error("DashScope request failed or returned an invalid response") from None


class DashScopeEmbeddingProvider:
    """Return ordered vectors from the OpenAI-compatible text embeddings API."""

    def __init__(
        self, settings: Settings, *, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._model = settings.embedding_model_name
        self._dimension = settings.embedding_dimension
        self._normalize = settings.embedding_normalize
        # text-embedding-v4 accepts at most ten inputs per request.
        self._batch_size = min(10, settings.embedding_batch_size)
        self._endpoint = _DashScopeEndpoint(
            settings.dashscope_base_url.rstrip("/") + "/embeddings",
            settings.dashscope_api_key,
            settings.dashscope_timeout_seconds,
            transport,
        )

    @property
    def dimension(self) -> int:
        return self._dimension

    async def embed_query(self, text: str) -> list[float]:
        return (await self.embed_documents([text]))[0]

    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence):
            raise RetrievalValidationError("embedding documents must be a sequence of strings")
        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise RetrievalValidationError("embedding text cannot be empty or whitespace")
        if not texts:
            return []
        vectors: list[list[float]] = []
        async with self._endpoint.open() as client:
            for start in range(0, len(texts), self._batch_size):
                batch = list(texts[start : start + self._batch_size])
                result = await self._endpoint.post(
                    client,
                    {
                        "model": self._model,
                        "input": batch,
                        "dimensions": self.dimension,
                        "encoding_format": "float",
                    },
                    _EmbeddingResponse,
                    EmbeddingInferenceError,
                )
                for row in _input_order(result.data, len(batch), EmbeddingInferenceError):
                    vector = row.embedding
                    if len(vector) != self.dimension:
                        raise EmbeddingDimensionError("DashScope embedding dimension mismatch")
                    norm = math.hypot(*vector)
                    if not math.isfinite(norm) or norm == 0:
                        raise EmbeddingInferenceError("DashScope returned an invalid vector norm")
                    if self._normalize:
                        vector = [value / norm for value in vector]
                    vectors.append(vector)
        return vectors


class DashScopeReranker:
    """Submit scoped candidate text and reattach its local identity by response index."""

    def __init__(
        self, settings: Settings, *, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._model = settings.reranker_model_name
        self._batch_size = settings.reranker_batch_size
        self._endpoint = _DashScopeEndpoint(
            settings.dashscope_rerank_url,
            settings.dashscope_api_key,
            settings.dashscope_timeout_seconds,
            transport,
        )

    async def rerank(
        self, query: str, candidates: Sequence[RerankCandidate], *, top_k: int | None = None
    ) -> list[RerankedResult]:
        copied = validate_rerank_request(query, candidates, top_k)
        if not copied:
            return []
        scores: list[float] = []
        async with self._endpoint.open() as client:
            for start in range(0, len(copied), self._batch_size):
                documents = [row.content for row in copied[start : start + self._batch_size]]
                result = await self._endpoint.post(
                    client,
                    {
                        "model": self._model,
                        "input": {"query": query, "documents": documents},
                        "parameters": {"top_n": len(documents), "return_documents": False},
                    },
                    _RerankResponse,
                    RerankerInferenceError,
                )
                rows = _input_order(result.output.results, len(documents), RerankerInferenceError)
                scores.extend(row.relevance_score for row in rows)
        return rank_scored_candidates(copied, scores, top_k)
