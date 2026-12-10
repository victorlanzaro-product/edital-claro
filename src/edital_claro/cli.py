"""CLI local. Sem rede e sem chave."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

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
    args = parser.parse_args(argv)
    chunks = ingest_manifest(args.manifest)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as handle:
        for chunk in chunks:
            handle.write(json.dumps(chunk.to_dict(), ensure_ascii=False) + "\n")
    documents = len({chunk.document_id for chunk in chunks})
    print(f"documentos={documents} chunks={len(chunks)} out={args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
