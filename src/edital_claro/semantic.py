"""Recuperação por embeddings locais. O modelo não entra no CI.

sentence-transformers e o peso do modelo ficam no extra `semantic`.
Sem o extra, o caminho BM25 segue intacto.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from edital_claro.ingest import Chunk

DEFAULT_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
EmbedFn = Callable[[list[str]], list[list[float]]]


class SemanticUnavailable(RuntimeError):
    """Dependência ou modelo ausente. Não é falha do BM25."""


def cosine_rank(
    question: str,
    chunks: list[Chunk],
    embed: EmbedFn,
    k: int = 3,
) -> list[Chunk]:
    if not chunks:
        return []
    vectors = embed([question, *[chunk.text for chunk in chunks]])
    query = vectors[0]
    scored: list[tuple[float, Chunk]] = []
    for chunk, vector in zip(chunks, vectors[1:], strict=True):
        scored.append((_cosine(query, vector), chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _score, chunk in scored[:k]]


def _cosine(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("vetores de tamanho diferente")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    norm = math.sqrt(sum(a * a for a in left) * sum(b * b for b in right))
    return 0.0 if norm == 0 else dot / norm


def load_sentence_embedder(model_name: str = DEFAULT_MODEL) -> EmbedFn:
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise SemanticUnavailable(
            "sentence-transformers ausente; use `uv sync --extra semantic` fora do CI"
        ) from error
    try:
        model = SentenceTransformer(model_name)
    except Exception as error:  # modelo, disco, memória ou rede
        raise SemanticUnavailable(
            f"não foi possível carregar {model_name}: {error}"
        ) from error

    def embed(texts: list[str]) -> list[list[float]]:
        return model.encode(texts, normalize_embeddings=True).tolist()

    return embed


def semantic_ranker(model_name: str = DEFAULT_MODEL):
    embed = load_sentence_embedder(model_name)

    def rank(question: str, chunks: list[Chunk], k: int = 3) -> list[Chunk]:
        return cosine_rank(question, chunks, embed, k=k)

    return rank
