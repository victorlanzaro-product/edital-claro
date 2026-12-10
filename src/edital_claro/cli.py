"""CLI local. Sem rede e sem chave."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from edital_claro.answer import ask, format_result
from edital_claro.fixtures import load_fiction_chunks
from edital_claro.ingest import ingest_manifest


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
