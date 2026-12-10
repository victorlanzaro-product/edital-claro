"""Edital fictício rotulado. Não é documento público nem dado real."""

from __future__ import annotations

from pathlib import Path

from edital_claro.ingest import Chunk, normalize

FICTION_LABEL = "FICTÍCIO"


def load_fiction_chunks(path: Path) -> list[Chunk]:
    raw = path.read_text(encoding="utf-8")
    if FICTION_LABEL not in raw.splitlines()[0]:
        raise ValueError("fixture sem rótulo FICTÍCIO na primeira linha")
    text = normalize(raw)
    document_id = path.stem
    return [
        Chunk(
            document_id=document_id,
            title="Edital Municipal de Exemplo nº 00/2099 (fictício)",
            section="1. DAS INSCRIÇÕES",
            page=1,
            location="pdf:1",
            item_url=f"https://example.invalid/{document_id}",
            file_url=f"https://example.invalid/{path.name}",
            accessed_on="2026-12-09",
            text=text,
        )
    ]
