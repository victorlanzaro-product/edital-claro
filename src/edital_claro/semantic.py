"""Recuperação por embeddings locais. O modelo não entra no CI.

O extra `semantic` instala ONNX Runtime. Torch/sentence-transformers
ficam de fora: nesta máquina cabiam cerca de 3,6 Gi livres.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from edital_claro.ingest import Chunk

DEFAULT_MODEL = "Xenova/all-MiniLM-L6-v2"
CONFIG_ID = "semantic-minilm-l6-onnx-v1"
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
    except ImportError:
        return _load_onnx_embedder(model_name)
    try:
        model = SentenceTransformer(model_name)
    except Exception:
        return _load_onnx_embedder(model_name)

    def embed(texts: list[str]) -> list[list[float]]:
        return model.encode(texts, normalize_embeddings=True).tolist()

    return embed


def _load_onnx_embedder(model_name: str) -> EmbedFn:
    try:
        import numpy as np
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer
    except ImportError as error:
        raise SemanticUnavailable(
            "onnxruntime/tokenizers ausentes; use `uv sync --extra semantic` fora do CI"
        ) from error
    try:
        onnx_path = hf_hub_download(model_name, "onnx/model_quantized.onnx")
        tok_path = hf_hub_download(model_name, "tokenizer.json")
    except Exception as error:
        raise SemanticUnavailable(
            f"não foi possível obter {model_name}: {error}"
        ) from error
    tokenizer = Tokenizer.from_file(tok_path)
    tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
    tokenizer.enable_truncation(max_length=256)
    session = ort.InferenceSession(onnx_path, providers=["CPUExecutionProvider"])
    input_names = {item.name for item in session.get_inputs()}

    def embed(texts: list[str]) -> list[list[float]]:
        encodings = tokenizer.encode_batch(texts)
        max_len = max(len(item.ids) for item in encodings)
        input_ids = np.zeros((len(encodings), max_len), dtype=np.int64)
        attention = np.zeros((len(encodings), max_len), dtype=np.int64)
        token_type = np.zeros((len(encodings), max_len), dtype=np.int64)
        for row, item in enumerate(encodings):
            length = len(item.ids)
            input_ids[row, :length] = item.ids
            attention[row, :length] = item.attention_mask
        feeds = {}
        if "input_ids" in input_names:
            feeds["input_ids"] = input_ids
        if "attention_mask" in input_names:
            feeds["attention_mask"] = attention
        if "token_type_ids" in input_names:
            feeds["token_type_ids"] = token_type
        hidden = session.run(None, feeds)[0]
        mask = attention[:, :, None]
        summed = (hidden * mask).sum(axis=1)
        counts = np.clip(attention.sum(axis=1, keepdims=True), 1, None)
        pooled = summed / counts
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        pooled = pooled / np.clip(norms, 1e-12, None)
        return pooled.astype(float).tolist()

    return embed


def semantic_ranker(model_name: str = DEFAULT_MODEL):
    embed = load_sentence_embedder(model_name)

    def rank(question: str, chunks: list[Chunk], k: int = 3) -> list[Chunk]:
        return cosine_rank(question, chunks, embed, k=k)

    return rank
