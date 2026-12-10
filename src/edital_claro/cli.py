"""CLI local. Sem rede e sem chave."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from edital_claro.answer import ask, format_result, rank_chunks
from edital_claro.eval import compare_reports, evaluate, load_cases, write_report
from edital_claro.fixtures import load_fiction_chunks
from edital_claro.ingest import ingest_manifest
from edital_claro.semantic import SemanticUnavailable, semantic_ranker


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="edital-claro")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser("ingest", help="Gera chunks JSONL a partir do manifesto")
    ingest.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/corpus/manifest.json"),
    )
    ingest.add_argument("--out", type=Path, required=True)
    ask_cmd = commands.add_parser("ask", help="Consulta extrativa com citação ou abstenção")
    ask_cmd.add_argument("--question", required=True)
    ask_cmd.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/corpus/manifest.json"),
    )
    ask_cmd.add_argument(
        "--fixture",
        type=Path,
        help="Edital fictício rotulado. Substitui o corpus público nesta consulta.",
    )
    ask_cmd.add_argument("--json", action="store_true")
    eval_cmd = commands.add_parser("eval", help="Métricas no split congelado")
    eval_cmd.add_argument("--cases", type=Path, default=Path("data/eval/cases.json"))
    eval_cmd.add_argument("--manifest", type=Path, default=Path("data/corpus/manifest.json"))
    eval_cmd.add_argument("--split", choices=("test", "dev", "all"), default="test")
    eval_cmd.add_argument("--out", type=Path, default=Path("data/derived/eval.json"))
    eval_cmd.add_argument(
        "--retriever",
        choices=("bm25", "semantic"),
        default="bm25",
    )
    eval_cmd.add_argument(
        "--compare",
        action="store_true",
        help="Roda BM25 e, se o modelo local existir, o candidato semântico no mesmo split",
    )
    args = parser.parse_args(argv)
    if args.command == "ingest":
        chunks = ingest_manifest(args.manifest)
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as handle:
            for chunk in chunks:
                handle.write(json.dumps(chunk.to_dict(), ensure_ascii=False) + "\n")
        documents = len({chunk.document_id for chunk in chunks})
        print(f"documentos={documents} chunks={len(chunks)} out={args.out}")
        return 0
    if args.command == "eval":
        dataset_id, cases = load_cases(args.cases, args.split)
        chunks = ingest_manifest(args.manifest)
        if args.compare:
            baseline = evaluate(
                cases,
                chunks,
                dataset_id=dataset_id,
                split=args.split,
                ranker=rank_chunks,
                config_id="bm25-extractive-v1",
            )
            try:
                candidate = evaluate(
                    cases,
                    chunks,
                    dataset_id=dataset_id,
                    split=args.split,
                    ranker=semantic_ranker(),
                    config_id="semantic-minilm-multilingual-v1",
                )
                payload = {
                    "status": "compared",
                    **compare_reports(baseline, candidate),
                    "baseline": baseline,
                    "candidate": candidate,
                }
            except SemanticUnavailable as error:
                payload = {
                    "status": "semantic_skipped",
                    "reason": str(error),
                    "baseline": baseline,
                }
            write_report(payload, args.out)
            print(json.dumps({k: payload[k] for k in payload if k not in {"baseline", "candidate"}}, ensure_ascii=False, indent=2))
            print(f"out={args.out}")
            return 0
        ranker = rank_chunks
        config_id = "bm25-extractive-v1"
        if args.retriever == "semantic":
            try:
                ranker = semantic_ranker()
                config_id = "semantic-minilm-multilingual-v1"
            except SemanticUnavailable as error:
                print(f"SEMÂNTICO INDISPONÍVEL: {error}")
                print("O eval BM25 segue disponível com --retriever bm25.")
                return 2
        report = evaluate(
            cases,
            chunks,
            dataset_id=dataset_id,
            split=args.split,
            ranker=ranker,
            config_id=config_id,
        )
        write_report(report, args.out)
        print(json.dumps(report["metrics"], ensure_ascii=False, indent=2))
        print(f"out={args.out}")
        return 0
    if args.fixture:
        chunks = load_fiction_chunks(args.fixture)
    else:
        chunks = ingest_manifest(args.manifest)
    result = ask(args.question, chunks)
    if args.json:
        print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_result(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
