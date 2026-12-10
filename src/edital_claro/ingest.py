"""Ingestão determinística do corpus versionado.

Cada chunk guarda o documento, a localização e as URLs do manifesto.
Texto recuperado é dado, não instrução.
"""

from __future__ import annotations

import html
import json
import re
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path

from pypdf import PdfReader

_SECTION = re.compile(
    r"^(?P<num>\d{1,2})\.\s+(?P<title>[A-ZÁÉÍÓÚÃÕÂÊÔÇ0-9][A-ZÁÉÍÓÚÃÕÂÊÔÇ0-9 \-–/]{4,90})$"
)
_PDF = "application/pdf"
_ODT = "application/vnd.oasis.opendocument.text"


def normalize(text: str) -> str:
    return " ".join(text.split())


@dataclass(frozen=True)
class Chunk:
    document_id: str
    title: str
    section: str | None
    page: int | None
    location: str
    item_url: str
    file_url: str
    accessed_on: str
    text: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def ingest_manifest(manifest_path: Path) -> list[Chunk]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest_path.parent
    chunks: list[Chunk] = []
    for document in manifest["documents"]:
        path = root / document["filename"]
        if not path.is_file():
            raise FileNotFoundError(path)
        media = document["media_type"]
        if media == _PDF:
            chunks.extend(_pdf_chunks(document, path))
        elif media == _ODT:
            chunks.extend(_odt_chunks(document, path))
        else:
            raise ValueError(f"tipo não suportado: {media}")
    for chunk in chunks:
        if not chunk.document_id or not chunk.location:
            raise ValueError("chunk sem documento ou localização")
        if not chunk.item_url or not chunk.file_url or not chunk.accessed_on:
            raise ValueError("chunk sem URL ou data de acesso")
        if not chunk.text:
            raise ValueError("chunk vazio")
        if chunk.page is not None and chunk.page < 1:
            raise ValueError("página inválida")
    return chunks


def _meta(document: dict) -> dict[str, str]:
    return {
        "document_id": document["id"],
        "title": document["title"],
        "item_url": document["item_url"],
        "file_url": document["file_url"],
        "accessed_on": document["accessed_on"],
    }


def _section_in(lines: list[str], carried: str | None) -> str | None:
    section = carried
    for line in lines:
        match = _SECTION.match(line.strip())
        if match:
            section = f"{match.group('num')}. {match.group('title').strip()}"
    return section


def _pdf_chunks(document: dict, path: Path) -> list[Chunk]:
    reader = PdfReader(str(path))
    expected = document.get("pages", {}).get("count")
    if isinstance(expected, int) and len(reader.pages) != expected:
        raise ValueError(
            f"{document['id']}: PDF tem {len(reader.pages)} páginas; manifesto diz {expected}"
        )
    meta = _meta(document)
    chunks: list[Chunk] = []
    carried: str | None = None
    for number, page in enumerate(reader.pages, start=1):
        raw = page.extract_text() or ""
        lines = [line.strip() for line in raw.splitlines() if line.strip()]
        carried = _section_in(lines, carried)
        text = normalize(raw)
        if not text:
            continue
        chunks.append(
            Chunk(
                section=carried,
                page=number,
                location=f"pdf:{number}",
                text=text,
                **meta,
            )
        )
    return chunks


def _odt_parts(path: Path) -> list[tuple[int, str, list[str]]]:
    xml = zipfile.ZipFile(path).read("content.xml").decode("utf-8")
    parts: list[tuple[int, str, list[str]]] = []
    for index, part in enumerate(xml.split("<text:soft-page-break/>"), start=1):
        marked = re.sub(r"</text:p>", "\n", part)
        marked = re.sub(r"</text:h>", "\n", marked)
        marked = re.sub(r"<text:line-break/>", "\n", marked)
        marked = re.sub(r"<text:tab/>", " ", marked)
        plain = html.unescape(re.sub(r"<[^>]+>", "", marked))
        lines = [line.strip() for line in plain.splitlines() if line.strip()]
        text = normalize(plain)
        if text:
            parts.append((index, text, lines))
    return parts


def _odt_chunks(document: dict, path: Path) -> list[Chunk]:
    meta = _meta(document)
    chunks: list[Chunk] = []
    carried: str | None = None
    for index, text, lines in _odt_parts(path):
        carried = _section_in(lines, carried)
        chunks.append(
            Chunk(
                section=carried,
                page=None,
                location=f"odt-segment:{index}",
                text=text,
                **meta,
            )
        )
    return chunks
