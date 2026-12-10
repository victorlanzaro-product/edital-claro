"""Contrato da issue 1: manifesto, trechos e dataset. Sem rede."""

from __future__ import annotations

import hashlib
import html
import json
import re
import unittest
import zipfile
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "corpus"
EVAL = ROOT / "data" / "eval"


def norm(text: str) -> str:
    return " ".join(text.split())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def pdf_pages(path: Path) -> list[str]:
    reader = PdfReader(str(path))
    return [norm(page.extract_text() or "") for page in reader.pages]


def odt_text(path: Path) -> str:
    xml = zipfile.ZipFile(path).read("content.xml").decode("utf-8")
    text = re.sub(r"</text:p>", "\n", xml)
    text = re.sub(r"</text:h>", "\n", text)
    text = re.sub(r"<text:line-break/>", "\n", text)
    text = re.sub(r"<text:tab/>", " ", text)
    text = re.sub(r"<[^>]+>", "", text)
    return norm(html.unescape(text))


def odt_before_first_break(path: Path) -> str:
    xml = zipfile.ZipFile(path).read("content.xml").decode("utf-8")
    head, _sep, _tail = xml.partition("<text:soft-page-break/>")
    text = re.sub(r"<[^>]+>", "", head)
    return norm(html.unescape(text))


class EvalContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))
        cls.dataset = json.loads((EVAL / "cases.json").read_text(encoding="utf-8"))
        cls.schema = json.loads((EVAL / "dataset.schema.json").read_text(encoding="utf-8"))
        cls.docs = {doc["id"]: doc for doc in cls.manifest["documents"]}

    def test_corpus_has_three_to_five_documents(self) -> None:
        self.assertGreaterEqual(len(self.docs), 3)
        self.assertLessEqual(len(self.docs), 5)

    def test_files_match_manifest(self) -> None:
        for doc in self.manifest["documents"]:
            path = CORPUS / doc["filename"]
            self.assertTrue(path.is_file(), doc["filename"])
            self.assertEqual(sha256(path), doc["sha256"])
            self.assertEqual(doc["accessed_on"], "2026-12-09")
            self.assertIn("Licença Padrão ENAP", doc["license"])
            self.assertIn("Proibido o uso comercial", doc["license"])
            self.assertTrue(doc["item_url"].startswith("https://repositorio.enap.gov.br/handle/"))
            self.assertTrue(doc["file_url"].startswith("https://repositorio.enap.gov.br/"))

    def test_pdf_page_counts_and_quotes(self) -> None:
        pages_by_doc: dict[str, list[str]] = {}
        for doc_id in (
            "enap-edital-100-2022",
            "enap-edital-68-2024",
            "enap-edital-77-2025",
        ):
            doc = self.docs[doc_id]
            pages = pdf_pages(CORPUS / doc["filename"])
            self.assertEqual(len(pages), doc["pages"]["count"])
            pages_by_doc[doc_id] = pages
        odt = self.docs["esaf-edital-18-2014-afrfb"]
        xml = zipfile.ZipFile(CORPUS / odt["filename"]).read("content.xml").decode("utf-8")
        self.assertEqual(
            xml.count("<text:soft-page-break/>"),
            odt["pages"]["soft_page_breaks_in_content_xml"],
        )
        self.assertIsNone(odt["pages"]["count"])

        for case in self.dataset["cases"]:
            for evidence in case["evidence"]:
                quote = norm(evidence["quote"])
                doc = self.docs[evidence["document_id"]]
                if doc["media_type"] == "application/pdf":
                    page = pages_by_doc[evidence["document_id"]][evidence["page"] - 1]
                    self.assertIn(quote, page, evidence["document_id"])
                else:
                    self.assertIsNone(evidence["page"])
                    self.assertIn("location", evidence)
                    self.assertIn(quote, odt_text(CORPUS / doc["filename"]))
                    self.assertIn(quote, odt_before_first_break(CORPUS / doc["filename"]))

    def test_absence_markers_are_missing(self) -> None:
        pages = pdf_pages(CORPUS / self.docs["enap-edital-68-2024"]["filename"])
        text = norm(" ".join(pages))
        case = next(item for item in self.dataset["cases"] if item["id"] == "enap-68-taxa")
        self.assertEqual(case["answerability"], "unanswerable")
        self.assertIsNone(case["expected_answer"])
        self.assertEqual(case["evidence"], [])
        for marker in case["absence_markers"]:
            haystack = text if "$" in marker else text.casefold()
            needle = marker if "$" in marker else marker.casefold()
            self.assertNotIn(needle, haystack)

    def test_dataset_rules(self) -> None:
        self.assertEqual(self.dataset["dataset_id"], "edital-claro-eval-v1")
        self.assertEqual(self.dataset["frozen_on"], "2026-12-09")
        ids = [case["id"] for case in self.dataset["cases"]]
        self.assertEqual(len(ids), len(set(ids)))
        seen = {"dev": set(), "test": set()}
        allowed_docs = set(self.docs)
        for case in self.dataset["cases"]:
            self.assertIn(case["split"], ("dev", "test"))
            self.assertIn(case["answerability"], ("answerable", "unanswerable"))
            seen[case["split"]].add(case["answerability"])
            for doc_id in case["document_ids"]:
                self.assertIn(doc_id, allowed_docs)
            if case["answerability"] == "answerable":
                self.assertIsInstance(case["expected_answer"], str)
                self.assertTrue(case["expected_answer"].strip())
                roles = [item["role"] for item in case["evidence"]]
                self.assertIn("supports_answer", roles)
                self.assertNotIn("absence_markers", case)
            else:
                self.assertIsNone(case["expected_answer"])
                self.assertNotIn(
                    "supports_answer",
                    [item["role"] for item in case["evidence"]],
                )
            for evidence in case["evidence"]:
                self.assertIn(evidence["document_id"], case["document_ids"])
                self.assertIn(
                    evidence["role"],
                    ("supports_answer", "marks_fact_outside_document"),
                )
        self.assertEqual(seen["dev"], {"answerable", "unanswerable"})
        self.assertEqual(seen["test"], {"answerable", "unanswerable"})

    def test_schema_names_the_contract_fields(self) -> None:
        required = set(self.schema["$defs"]["case"]["required"])
        self.assertTrue(
            {"id", "split", "question", "answerability", "expected_answer", "evidence"}
            <= required
        )
        self.assertEqual(
            self.schema["$defs"]["case"]["properties"]["split"]["enum"],
            ["dev", "test"],
        )
        self.assertTrue((EVAL / "rubrica-suporte-citacao.md").is_file())


if __name__ == "__main__":
    unittest.main()
