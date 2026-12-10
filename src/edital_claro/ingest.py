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

_HEAD_LINE = re.compile(
    r"^(?P<num>\d{1,2})\s*[.\-–]\s+(?P<title>[A-ZÁÉÍÓÚÃÕÂÊÔÇ][A-ZÁÉÍÓÚÃÕÂÊÔÇ0-9 \-–/ºª]*)$"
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


def _is_title(title: str) -> bool:
    words = title.split()
    letters = [char for char in title if char.isalpha()]
    return (
        len(words) >= 2
        and len(letters) >= 4
        and all(not char.islower() for char in letters)
    )


def _headings(lines: list[str]) -> list[tuple[int, str]]:
    """Títulos de seção de primeiro nível, na ordem em que aparecem.

    Aceita «1. DO OBJETO», «7 - DOS CANDIDATOS COM DEFICIÊNCIA» e o PDF
    que quebra o número, o ponto e o título em linhas separadas. Não trata
    «1.1» nem item de lista em minúsculas como seção.
    """
    cleaned = [line.strip() for line in lines]
    found: list[tuple[int, str]] = []
    index = 0
    while index < len(cleaned):
        line = cleaned[index]
        match = _HEAD_LINE.match(line)
        if match and _is_title(match.group("title")):
            found.append((index, f"{match.group('num')}. {match.group('title').strip()}"))
            index += 1
            continue
        if (
            re.fullmatch(r"\d{1,2}", line)
            and index + 2 < len(cleaned)
            and cleaned[index + 1] in {".", "-", "–"}
            and _is_title(cleaned[index + 2])
        ):
            found.append((index, f"{line}. {cleaned[index + 2]}"))
            index += 3
            continue
        index += 1
    return found


def _ignorable_before_heading(line: str) -> bool:
    text = line.strip()
    if not text:
        return True
    if text.startswith("http://") or text.startswith("https://"):
        return True
    if "SEI/ENAP" in text or "sei.enap.gov.br" in text:
        return True
    return bool(re.fullmatch(r"\d{1,2}/\d{1,2}", text))


def _section_at_start(lines: list[str], carried: str | None) -> tuple[str | None, str | None]:
    """Seção que vale no início do trecho, e a última seção vista nele.

    Um título que só aparece mais adiante não rotula este trecho. Ele passa
    a valer no trecho seguinte, se aquele começar ainda sob esse título.
    """
    headings = _headings(lines)
    last = headings[-1][1] if headings else carried
    if not headings:
        return carried, last
    first_index, first_label = headings[0]
    opens_here = all(_ignorable_before_heading(line) for line in lines[:first_index])
    if carried is None or opens_here:
        return first_label, last
    return carried, last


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
        section, carried = _section_at_start(lines, carried)
        text = normalize(raw)
        if not text:
            continue
        chunks.append(
            Chunk(
                section=section,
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
        section, carried = _section_at_start(lines, carried)
        chunks.append(
            Chunk(
                section=section,
                page=None,
                location=f"odt-segment:{index}",
                text=text,
                **meta,
            )
        )
    return chunks
