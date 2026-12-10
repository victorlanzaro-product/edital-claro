"""Parsing e metadados da ingestão. Os arquivos vêm do corpus versionado."""

from __future__ import annotations

import json
from pathlib import Path

from edital_claro.cli import main
from edital_claro.ingest import ingest_manifest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "corpus" / "manifest.json"
CASES = ROOT / "data" / "eval" / "cases.json"


def test_chunks_keep_source_and_cover_pdf_pages() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    chunks = ingest_manifest(MANIFEST)
    by_doc: dict[str, list] = {}
    for chunk in chunks:
        assert chunk.document_id
        assert chunk.location
        assert chunk.item_url.startswith("https://")
        assert chunk.file_url.startswith("https://")
        assert chunk.accessed_on == "2026-12-09"
        assert chunk.text
        assert chunk.section is None or chunk.section.strip()
        by_doc.setdefault(chunk.document_id, []).append(chunk)

    for document in manifest["documents"]:
        found = by_doc[document["id"]]
        assert {chunk.item_url for chunk in found} == {document["item_url"]}
        assert {chunk.file_url for chunk in found} == {document["file_url"]}
        if document["media_type"] == "application/pdf":
            pages = [chunk.page for chunk in found]
            assert pages == list(range(1, document["pages"]["count"] + 1))
            assert all(chunk.location == f"pdf:{chunk.page}" for chunk in found)
        else:
            assert all(chunk.page is None for chunk in found)
            assert any(chunk.location == "odt-segment:1" for chunk in found)


def test_eval_quotes_land_on_the_recorded_location() -> None:
    chunks = ingest_manifest(MANIFEST)
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    checked = 0
    for case in cases["cases"]:
        for evidence in case["evidence"]:
            quote = " ".join(evidence["quote"].split())
            matches = [
                chunk
                for chunk in chunks
                if chunk.document_id == evidence["document_id"] and quote in chunk.text
            ]
            assert matches, evidence["quote"][:40]
            if evidence["page"] is not None:
                assert any(chunk.page == evidence["page"] for chunk in matches)
            checked += 1
    assert checked >= 4


def _by_location(document_id: str) -> dict[str, object]:
    return {
        chunk.location: chunk
        for chunk in ingest_manifest(MANIFEST)
        if chunk.document_id == document_id
    }


def test_section_is_the_heading_in_force_at_the_start() -> None:
    edital_100 = _by_location("enap-edital-100-2022")
    assert edital_100["pdf:1"].section == "1. DAS DISPOSIÇÕES PRELIMINARES"
    assert edital_100["pdf:2"].section == "3. DA SUBMISSÃO DE INICIATIVAS"

    edital_68 = _by_location("enap-edital-68-2024")
    assert edital_68["pdf:1"].section == "1. DO OBJETO"
    assert edital_68["pdf:2"].section == "2. DAS DISPOSIÇÕES PRELIMINARES"

    edital_77 = _by_location("enap-edital-77-2025")
    assert edital_77["pdf:1"].section == "1. DO OBJETO"
    assert edital_77["pdf:2"].section == "2. DAS DISPOSIÇÕES PRELIMINARES"

    receita = _by_location("esaf-edital-18-2014-afrfb")
    assert receita["odt-segment:4"].section == "7. DOS CANDIDATOS COM DEFICIÊNCIA"


def test_cli_writes_jsonl(tmp_path: Path) -> None:
    out = tmp_path / "chunks.jsonl"
    assert main(["ingest", "--manifest", str(MANIFEST), "--out", str(out)]) == 0
    rows = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert rows
    assert all(row["document_id"] and row["location"] and row["accessed_on"] for row in rows)
