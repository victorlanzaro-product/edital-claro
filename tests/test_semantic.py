"""Ranker semântico com embedder falso. Sem sentence-transformers no CI."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from edital_claro.cli import main
from edital_claro.eval import compare_reports, evaluate
from edital_claro.ingest import Chunk
from edital_claro.semantic import SemanticUnavailable, cosine_rank, load_sentence_embedder


def _chunk(doc: str, location: str, text: str) -> Chunk:
    return Chunk(
        document_id=doc,
        title=doc,
        section=None,
        page=1,
        location=location,
        item_url="https://example.invalid/item",
        file_url="https://example.invalid/file",
        accessed_on="2026-12-09",
        text=text,
    )


def _hash_embed(texts: list[str]) -> list[list[float]]:
    dim = 32
    vectors = []
    for text in texts:
        vec = [0.0] * dim
        for token in text.casefold().split():
            if len(token) < 4:
                continue
            index = int(hashlib.md5(token.encode()).hexdigest(), 16) % dim
            vec[index] += 1.0
        vectors.append(vec)
    return vectors


def test_cosine_rank_prefers_overlapping_text() -> None:
    chunks = [
        _chunk("a", "pdf:1", "cronograma de premiação e selo"),
        _chunk("b", "pdf:2", "equipe executora composta por servidores"),
    ]
    ranked = cosine_rank("quantos servidores na equipe executora", chunks, _hash_embed, k=1)
    assert ranked[0].document_id == "b"


def test_evaluate_accepts_a_semantic_ranker() -> None:
    chunks = [
        _chunk("enap-edital-100-2022", "pdf:2", "composta por no mínimo 2 (dois) e no máximo 20 (vinte) servidores.")
    ]
    cases = [
        {
            "id": "toy",
            "split": "test",
            "question": "quantos servidores na equipe executora",
            "answerability": "answerable",
            "evidence": [
                {
                    "document_id": "enap-edital-100-2022",
                    "page": 1,
                    "quote": "composta por no mínimo 2 (dois) e no máximo 20 (vinte) servidores.",
                    "role": "supports_answer",
                }
            ],
        }
    ]

    def ranker(question, items, k):
        return cosine_rank(question, items, _hash_embed, k=k)

    report = evaluate(
        cases,
        chunks,
        dataset_id="toy",
        split="test",
        ranker=ranker,
        config_id="semantic-fake",
    )
    assert report["config_id"] == "semantic-fake"
    assert report["metrics"]["recall_at_3"]["denominator"] == 1


def test_compare_table_refuses_statistical_claim() -> None:
    baseline = evaluate(
        [],
        [],
        dataset_id="toy",
        split="test",
        config_id="bm25-extractive-v1",
    )
    table = compare_reports(baseline, baseline)
    assert table["claim"] == "dataset pequeno; sem ganho estatístico"
    assert {row["metric"] for row in table["rows"]} >= {
        "recall_at_3",
        "mrr_at_3",
        "citation_coverage",
        "citation_support",
        "correct_abstention",
    }


def test_sentence_transformers_is_optional() -> None:
    try:
        load_sentence_embedder("does-not-exist")
    except SemanticUnavailable:
        return
    raise AssertionError("esperado SemanticUnavailable sem o extra ou sem o modelo")


def test_compare_cli_keeps_bm25_when_model_missing(tmp_path: Path) -> None:
    out = tmp_path / "compare.json"
    code = main(["eval", "--split", "test", "--compare", "--out", str(out)])
    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["status"] in {"compared", "semantic_skipped"}
    assert payload["baseline"]["config_id"] == "bm25-extractive-v1"
    if payload["status"] == "semantic_skipped":
        assert payload["reason"]
