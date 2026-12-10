"""Harness de eval no split de teste. Não ajusta o BM25."""

from __future__ import annotations

import json
from pathlib import Path

from edital_claro.cli import main
from edital_claro.eval import evaluate, load_cases, metrics_view
from edital_claro.ingest import ingest_manifest

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "data" / "eval" / "cases.json"
MANIFEST = ROOT / "data" / "corpus" / "manifest.json"
BASELINE = ROOT / "data" / "eval" / "baseline-bm25-v1.json"


def test_eval_cli_writes_numerators(tmp_path: Path) -> None:
    out = tmp_path / "eval.json"
    assert main(["eval", "--split", "test", "--out", str(out)]) == 0
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["split"] == "test"
    assert report["config_id"] == "bm25-extractive-v1"
    for name in (
        "recall_at_3",
        "mrr_at_3",
        "citation_coverage",
        "citation_support",
        "correct_abstention",
    ):
        metric = report["metrics"][name]
        assert "numerator" in metric and "denominator" in metric
        assert metric["denominator"] > 0
    ids = {row["id"] for row in report["cases"]}
    assert "enap-68-municipio" not in ids
    assert "enap-100-equipe" in ids


def test_test_split_matches_frozen_baseline() -> None:
    dataset_id, cases = load_cases(CASES, "test")
    chunks = ingest_manifest(MANIFEST)
    report = evaluate(cases, chunks, dataset_id=dataset_id, split="test")
    frozen = json.loads(BASELINE.read_text(encoding="utf-8"))
    assert metrics_view(report) == frozen
