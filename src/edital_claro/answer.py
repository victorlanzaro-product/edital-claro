"""Resposta extrativa com BM25. Sem evidência válida, abstém-se.

Texto recuperado é dado, não instrução. Nenhuma afirmação factual sai
sem citação cujo trecho exista no chunk apontado.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from edital_claro.ingest import Chunk, normalize

_TOKEN = re.compile(r"[0-9A-Za-zÀ-ÿ]{4,}")
_STOP = {
    "como",
    "para",
    "pelo",
    "pela",
    "qual",
    "quais",
    "quando",
    "onde",
    "quem",
    "este",
    "esta",
    "isso",
    "aquele",
    "sobre",
    "deste",
    "desta",
    "neste",
    "nesta",
}


@dataclass(frozen=True)
class Citation:
    document_id: str
    page: int | None
    location: str
    quote: str


@dataclass(frozen=True)
class AskResult:
    status: str
    answer: str | None
    citations: tuple[Citation, ...]
    reason: str

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "answer": self.answer,
            "citations": [
                {
                    "document_id": item.document_id,
                    "page": item.page,
                    "location": item.location,
                    "quote": item.quote,
                }
                for item in self.citations
            ],
            "reason": self.reason,
        }


def tokenize(text: str) -> list[str]:
    return [
        token.casefold()
        for token in _TOKEN.findall(text)
        if token.casefold() not in _STOP
    ]


def citation_is_valid(citation: Citation, chunks: list[Chunk]) -> bool:
    quote = normalize(citation.quote)
    if not quote or not citation.document_id or not citation.location:
        return False
    for chunk in chunks:
        if chunk.document_id != citation.document_id:
            continue
        if chunk.location != citation.location:
            continue
        if citation.page is not None and chunk.page != citation.page:
            return False
        return quote in normalize(chunk.text)
    return False


def require_valid_citations(result: AskResult, chunks: list[Chunk]) -> AskResult:
    if result.status == "answer":
        if result.answer is None or not result.citations:
            raise ValueError("resposta factual sem citação")
        if not all(citation_is_valid(item, chunks) for item in result.citations):
            raise ValueError("citação inválida")
    return result


def _content_tokens(question: str, chunk: Chunk) -> set[str]:
    ignore = set(tokenize(chunk.title)) | set(tokenize(chunk.document_id.replace("-", " ")))
    return set(tokenize(question)) - ignore


def _overlap(question: str, text: str, chunk: Chunk) -> int:
    tokens = _content_tokens(question, chunk)
    if not tokens:
        return 0
    return len(tokens & set(tokenize(text)))


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[\.!?])\s+", text) if part.strip()]


def _quote_from(chunk: Chunk, question: str) -> str | None:
    ranked = sorted(
        _sentences(chunk.text),
        key=lambda item: _overlap(question, item, chunk),
        reverse=True,
    )
    if not ranked:
        return None
    best = ranked[0]
    if _overlap(question, best, chunk) < 2:
        return None
    return normalize(best)[:280]


def rank_chunks(question: str, chunks: list[Chunk], k: int = 3) -> list[Chunk]:
    if not chunks:
        return []
    corpus = [tokenize(chunk.text) for chunk in chunks]
    bm25 = BM25Okapi(corpus)
    query = tokenize(question)
    scores = bm25.get_scores(query if query else [""])
    order = sorted(range(len(chunks)), key=lambda index: scores[index], reverse=True)
    return [chunks[index] for index in order[:k]]


Ranker = Callable[[str, list[Chunk], int], list[Chunk]]


def ask(
    question: str,
    chunks: list[Chunk],
    k: int = 3,
    ranker: Ranker | None = None,
) -> AskResult:
    if not chunks:
        return AskResult("abstain", None, (), "corpus vazio")
    choose = ranker or rank_chunks
    ranked = choose(question, chunks, k)
    for chunk in ranked:
        quote = _quote_from(chunk, question)
        if not quote:
            continue
        citation = Citation(
            document_id=chunk.document_id,
            page=chunk.page,
            location=chunk.location,
            quote=quote,
        )
        result = AskResult("answer", quote, (citation,), "trecho recuperado")
        return require_valid_citations(result, chunks)
    return AskResult(
        "abstain",
        None,
        (),
        "nenhum trecho recuperado sustenta a pergunta",
    )


def format_result(result: AskResult) -> str:
    if result.status != "answer":
        return f"ABSTENÇÃO: {result.reason}"
    lines = [result.answer or ""]
    for item in result.citations:
        page = f"p. {item.page}" if item.page is not None else item.location
        lines.append(f"Fonte: {item.document_id} ({page})")
        lines.append(f"Trecho: {item.quote}")
    return "\n".join(lines)
