# Experimento: BM25 vs embeddings locais

Split: `test` de `edital-claro-eval-v1`. k = 3. Configuração BM25: `bm25-extractive-v1`. Candidato previsto: `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (`semantic-minilm-multilingual-v1`).

Dataset pequeno (3 perguntas com evidência `supports_answer` no test). **Não há ganho estatístico.**

## Tabela (split test)

| Métrica | Baseline BM25 | Candidato semântico |
|---|---|---|
| Recall@3 | 3/3 = 1,0 | não executado |
| MRR@3 | 2,5/3 ≈ 0,83 | não executado |
| Cobertura de citação | 4/4 = 1,0 | não executado |
| Suporte de citação (automático) | 1/3 ≈ 0,33 | não executado |
| Abstenção correta | 0/1 = 0,0 | não executado |

Fonte do baseline: `data/eval/baseline-bm25-v1.json`.

## O que rodou nesta máquina

- `uv run pytest -q` sem o extra `semantic`: o eval BM25 e o ranker com embedder falso passaram.
- `uv run edital-claro eval --compare` sem o extra: status `semantic_skipped`; o relatório BM25 foi gravado.
- O extra `semantic` não foi instalado aqui. O lockfile resolve `sentence-transformers` com Torch e pacotes NVIDIA. A máquina tinha cerca de 3,6 Gi de RAM disponível. Não houve download do modelo.

Para repetir o candidato, fora do CI e com disco/RAM suficientes:

```bash
uv sync --extra semantic
uv run edital-claro eval --split test --compare --out data/derived/compare.json
```

O CI continua em `uv sync --frozen` + `pytest`, sem rede de modelo e sem API.

## Limites

- O suporte 1/3 e a abstenção 0/1 descrevem o BM25 atual, não o harness.
- Embeddings dependem de download local; o CI não os baixa.
- Texto recuperado continua dado não confiável.
