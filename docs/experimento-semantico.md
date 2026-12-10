# Experimento: BM25 vs embeddings locais

Split: `test` de `edital-claro-eval-v1`. k = 3.

- Baseline: `bm25-extractive-v1`
- Candidato: `semantic-minilm-l6-onnx-v1` — modelo aberto `Xenova/all-MiniLM-L6-v2` (ONNX quantizado, 384 dimensões, CPU). English-centric MiniLM; não é o MiniLM multilíngue L12.

Torch + `paraphrase-multilingual-MiniLM-L12-v2` não foi instalado: nesta máquina havia cerca de 3,5 Gi livres e o extra anterior puxava Torch/NVIDIA.

Dataset pequeno (3 perguntas com evidência `supports_answer` no test). **Não há ganho estatístico.**

## Tabela (split test)

| Métrica | Baseline BM25 | Candidato MiniLM-L6 ONNX |
|---|---|---|
| Recall@3 | 3/3 = 1,0 | 1/3 ≈ 0,33 |
| MRR@3 | 2,5/3 ≈ 0,83 | 1/3 ≈ 0,33 |
| Cobertura de citação | 4/4 = 1,0 | 2/2 = 1,0 |
| Suporte de citação (automático) | 1/3 ≈ 0,33 | 0/2 = 0,0 |
| Abstenção correta | 0/1 = 0,0 | 1/1 = 1,0 |

Fonte: `data/eval/compare-bm25-vs-minilm-l6.json`, gerado por:

```bash
uv sync --extra semantic
uv run edital-claro eval --split test --compare --out data/eval/compare-bm25-vs-minilm-l6.json
```

## O que rodou nesta máquina

- Extra `semantic`: `onnxruntime`, `tokenizers`, `huggingface-hub` (sem Torch).
- Download local de `Xenova/all-MiniLM-L6-v2` (`onnx/model_quantized.onnx` + `tokenizer.json`).
- Compare no split `test`: status `compared`, cerca de 11 s depois do modelo carregado.
- `uv run pytest -q` sem o extra: 21 testes, sem baixar modelo.

O CI continua em `uv sync --frozen` + `pytest`, sem extra e sem rede de modelo.

## Limites

- O MiniLM-L6 é curto e treinado sobretudo em inglês; os editais são em português.
- Recall e MRR do candidato ficaram abaixo do BM25 neste conjunto; isso não autoriza escolher um nem o outro para produção.
- O suporte automático usa o trecho congelado, não um juiz LLM.
- Texto recuperado continua dado não confiável.
