"""Citação válida, citação quebrada e pergunta sem suporte."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from edital_claro.answer import AskResult, Citation, ask, citation_is_valid, require_valid_citations
from edital_claro.cli import main
from edital_claro.fixtures import load_fiction_chunks

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data" / "fixtures" / "edital-ficticio-v1.md"
CASES = ROOT / "data" / "fixtures" / "ask-cases.json"


def test_answerable_fiction_case_cites_the_reference() -> None:
    chunks = load_fiction_chunks(FIXTURE)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    case = next(item for item in cases["cases"] if item["id"] == "fiction-answerable")
    result = ask(case["question"], chunks)
    assert result.status == "answer"
    assert case["expected_answer_contains"] in (result.answer or "")
    assert result.citations
    citation = result.citations[0]
    assert citation.document_id == case["reference"]["document_id"]
    assert citation.page == case["reference"]["page"]
    assert case["reference"]["quote"] in citation.quote
    assert citation_is_valid(citation, chunks)


def test_unsupported_question_abstains() -> None:
    chunks = load_fiction_chunks(FIXTURE)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    case = next(item for item in cases["cases"] if item["id"] == "fiction-unanswerable")
    result = ask(case["question"], chunks)
    assert result.status == "abstain"
    assert result.answer is None
    assert result.citations == ()


def test_broken_citation_is_rejected() -> None:
    chunks = load_fiction_chunks(FIXTURE)
    broken = AskResult(
        status="answer",
        answer="A taxa é de mil reais.",
        citations=(
            Citation(
                document_id="edital-ficticio-v1",
                page=1,
                location="pdf:1",
                quote="A taxa é de mil reais.",
            ),
        ),
        reason="teste",
    )
    assert not citation_is_valid(broken.citations[0], chunks)
    with pytest.raises(ValueError, match="citação inválida"):
        require_valid_citations(broken, chunks)


def test_cli_answer_and_abstain(capsys) -> None:
    question = "A inscrição no Edital Municipal de Exemplo nº 00/2099 é gratuita?"
    assert main(["ask", "--fixture", str(FIXTURE), "--question", question]) == 0
    out = capsys.readouterr().out
    assert "A inscrição é gratuita" in out
    assert "Fonte: edital-ficticio-v1" in out
    empty = "Qual é o valor da taxa de inscrição em reais no Edital Municipal de Exemplo nº 00/2099?"
    assert main(["ask", "--fixture", str(FIXTURE), "--question", empty]) == 0
    out = capsys.readouterr().out
    assert out.startswith("ABSTENÇÃO")
