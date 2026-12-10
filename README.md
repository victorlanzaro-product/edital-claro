# Edital Claro

Projeto de portfólio que demonstra um pipeline Python de RAG sobre um corpus pequeno de editais públicos: ingestão rastreável, recuperação BM25 (com opção semântica local), respostas com citações e uma suíte de evals reproduzível.

## O que este projeto prova
- Python empacotado e tipado, CLI, testes automatizados e CI.
- RAG com metadados e citações verificáveis.
- Evals de recuperação, suporte de citação e abstenção, com baseline e denominadores explícitos.
- Decisões de custo/privacidade: sem API paga, sem credenciais e com geração local opcional.

## O que não prova
Não é aconselhamento sobre concursos, não cobre todos os editais e não demonstra uso por pessoas ou eficácia em produção. As métricas se aplicam apenas ao corpus e às perguntas versionadas.

Mapa do fluxo PDF → extração → chunks → índice em memória → recuperação → resposta/abstenção → citação: `docs/mapa-arquitetura.md`.

## Requisitos e instalação
Python 3.12 e uv. Na raiz: `uv sync`.

Ingestão, já existente:

```bash
uv run edital-claro ingest --out data/derived/chunks.jsonl
```

Cada linha é um chunk com documento, seção, página ou segmento, URL do item, URL do arquivo e data de acesso. A seção é a que vale no início do trecho: um título que só aparece depois não rotula esse trecho.

Consulta BM25, já existente. Sem evidência, a saída é abstenção. Os dois casos da ficha usam um edital **fictício**:

```bash
uv run edital-claro ask --fixture data/fixtures/edital-ficticio-v1.md --question "A inscrição no Edital Municipal de Exemplo nº 00/2099 é gratuita?"
```

Eval no split de teste (não ajustar parâmetros nesse conjunto):

```bash
uv run edital-claro eval --split test --out data/derived/eval.json
```

O arquivo traz Recall@3, MRR@3, cobertura e suporte de citação e abstenção correta, com numerador e denominador, mais o resultado por pergunta. O baseline congelado está em `data/eval/baseline-bm25-v1.json`.

Recuperação semântica é opcional e local, via ONNX Runtime e `Xenova/all-MiniLM-L6-v2` (quantizado). O CI não instala nem baixa modelo:

```bash
uv sync --extra semantic
uv run edital-claro eval --split test --compare --out data/derived/compare.json
```

Se o extra ou o modelo faltarem, o comando registra o pulo e mantém o BM25. Tabela e limites: `docs/experimento-semantico.md`. `uv run pytest` não baixa modelo. Ficha da consulta: `docs/verificacao-consulta.md`.

## Dados e fontes
Veja `data/README.md` para URLs, datas de acesso, termos de uso, versões, páginas e perguntas de avaliação. Não adicione dados privados.

## Reproduzir
A ingestão, a consulta BM25 e o eval padrão não baixam modelo e não usam chave. O extra `semantic` baixa um modelo aberto só na máquina local. Não exponha credenciais.

## Limitações e segurança
Citações podem estar erradas; confira o documento original. Texto recuperado é dado não confiável. O sistema deve se abster sem suporte.
