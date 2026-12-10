"""Eval reproduzível no split congelado. Não ajusta parâmetros no test.

Recall@3 e MRR@3 usam os trechos supports_answer. Cobertura e suporte de
citação usam a rubrica automática contra o trecho congelado, não um juiz LLM.
Abstenção correta vale só para casos unanswerable.
"""

from __future__ import annotations

import json
from pathlib import Path

from edital_claro.answer import ask, citation_is_valid, rank_chunks
from edital_claro.ingest import Chunk, normalize

CONFIG_ID = "bm25-extractive-v1"
K = 3


def _relevant(chunk: Chunk, evidence: dict) -> bool:
    if chunk.document_id != evidence["document_id"]:
        return False
    if evidence.get("page") is not None:
        return chunk.page == evidence["page"]
    return normalize(evidence["quote"]) in normalize(chunk.text)


def _retrieval_hits(ranked: list[Chunk], evidence: list[dict]) -> list[int]:
    ranks: list[int] = []
    for item in evidence:
        if item.get("role") != "supports_answer":
            continue
        for index, chunk in enumerate(ranked, start=1):
            if _relevant(chunk, item):
                ranks.append(index)
                break
    return ranks


def evaluate(
    cases: list[dict],
    chunks: list[Chunk],
    *,
    dataset_id: str,
    split: str,
) -> dict:
    rows: list[dict] = []
    recall_num = 0
    recall_den = 0
    mrr_sum = 0.0
    mrr_den = 0
    answered = 0
    covered = 0
    support_num = 0
    support_den = 0
    abstain_num = 0
    abstain_den = 0

    for case in cases:
        ranked = rank_chunks(case["question"], chunks, k=K)
        result = ask(case["question"], chunks, k=K)
        supporting = [item for item in case.get("evidence", []) if item.get("role") == "supports_answer"]
        retrieval: dict[str, object] = {"eligible": False}
        if supporting:
            hits = _retrieval_hits(ranked, supporting)
            recall_den += 1
            mrr_den += 1
            full = len(hits) == len(supporting)
            if full:
                recall_num += 1
            first = min(hits) if hits else None
            if first:
                mrr_sum += 1.0 / first
            retrieval = {
                "eligible": True,
                "recall_hit": full,
                "first_relevant_rank": first,
                "top_locations": [chunk.location for chunk in ranked],
            }

        valid_citations = [
            citation_is_valid(item, chunks) for item in result.citations
        ]
        if result.status == "answer":
            answered += 1
            if result.citations and all(valid_citations):
                covered += 1
            if supporting:
                support_den += 1
                cited_text = " ".join(item.quote for item in result.citations)
                if any(normalize(item["quote"]) in normalize(cited_text) for item in supporting):
                    support_num += 1

        if case["answerability"] == "unanswerable":
            abstain_den += 1
            if result.status == "abstain":
                abstain_num += 1

        rows.append(
            {
                "id": case["id"],
                "split": case["split"],
                "answerability": case["answerability"],
                "status": result.status,
                "answer": result.answer,
                "citations": [
                    {
                        "document_id": item.document_id,
                        "page": item.page,
                        "location": item.location,
                        "quote": item.quote,
                    }
                    for item in result.citations
                ],
                "retrieval": retrieval,
            }
        )

    def ratio(num: int, den: int) -> dict[str, object]:
        return {
            "numerator": num,
            "denominator": den,
            "value": None if den == 0 else num / den,
        }

    return {
        "config_id": CONFIG_ID,
        "dataset_id": dataset_id,
        "split": split,
        "k": K,
        "metrics": {
            "recall_at_3": ratio(recall_num, recall_den),
            "mrr_at_3": {
                "numerator": mrr_sum,
                "denominator": mrr_den,
                "value": None if mrr_den == 0 else mrr_sum / mrr_den,
            },
            "citation_coverage": ratio(covered, answered),
            "citation_support": ratio(support_num, support_den),
            "correct_abstention": ratio(abstain_num, abstain_den),
        },
        "notes": {
            "citation_support": "automático contra o trecho congelado; não é juiz LLM nem revisão humana",
            "split": "métricas do split pedido; não ajustar parâmetros no test",
        },
        "cases": rows,
    }


def load_cases(path: Path, split: str) -> tuple[str, list[dict]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload["cases"]
    if split != "all":
        cases = [item for item in cases if item["split"] == split]
    return payload["dataset_id"], cases


def write_report(report: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def metrics_view(report: dict) -> dict:
    return {
        "config_id": report["config_id"],
        "dataset_id": report["dataset_id"],
        "split": report["split"],
        "k": report["k"],
        "metrics": report["metrics"],
    }
