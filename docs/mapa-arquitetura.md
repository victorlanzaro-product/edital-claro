# How: PDF → resposta citada

Formato alinhado a [poteto/how](https://github.com/poteto/how): Overview, Key Concepts, How It Works, Where Things Live, Gotchas. Conferido contra o código em `main` `f0a4fad776174b879dea5e51ec6bcb4c9b3d84b5`. Não descreve Loft nem dados de empregador.

## Overview

Edital Claro é uma CLI Python que, a partir de arquivos versionados no repositório, devolve um trecho do documento com citação conferível — ou se abstém. Não há servidor, interface web, API paga nem modelo de linguagem gerando texto. A “resposta” factual é o próprio quote extraído do chunk, validado contra o texto normalizado.

O caminho padrão da consulta (`edital-claro ask` sem `--fixture`) relê o manifesto e os arquivos do corpus a cada execução. O JSONL que `edital-claro ingest` grava não é lido de volta por `ask` nem por `eval`.

## Key Concepts

- **Manifesto** (`data/corpus/manifest.json`): lista os documentos com `id`, `filename`, `media_type`, URLs, data de acesso e, nos PDFs, contagem de páginas esperada.
- **Chunk** (`edital_claro.ingest.Chunk`): um trecho com `document_id`, `title`, `section`, `page`, `location`, `item_url`, `file_url`, `accessed_on`, `text`.
- **Ranker**: função `(pergunta, chunks, k) → lista de Chunk`. O padrão é BM25 em `rank_chunks`. O semântico só entra se o chamador passar outro ranker.
- **AskResult**: `status` `answer` ou `abstain`, `answer` (quote ou `None`), `citations`, `reason`.
- **Citação válida**: `document_id` + `location` batem com um chunk; `page` se presente bate; o quote normalizado é substring do texto do chunk.

## How It Works

Fluxo pedido pela issue #7. Cada etapa aponta a um componente existente. Lacunas estão marcadas; nada abaixo inventa módulo que o repositório não contém.

```mermaid
flowchart TD
  pdf[PDF ou ODT no manifesto]
  parse[pypdf / content.xml]
  chunk[Chunk com metadados]
  jsonl[JSONL opcional]
  idx[BM25 em memória]
  retr[Top-k chunks]
  quote[Sentença com overlap]
  cite[Fonte e Trecho ou ABSTENÇÃO]
  pdf --> parse --> chunk
  chunk --> jsonl
  chunk --> idx --> retr --> quote --> cite
  jsonl -.->|não lido por ask/eval| gapJsonl[Lacuna: artefato morto no runtime]
```

### 1. PDF (entrada)

| | |
|---|---|
| Componente | `data/corpus/manifest.json` + arquivos em `data/corpus/` |
| Entrada | Registro com `filename` e `media_type` |
| Saída | Caminho local do arquivo, se existir |

`ingest_manifest` em `src/edital_claro/ingest.py` abre o JSON, resolve `root / filename` e falha se o arquivo não existir. O corpus em `main` tem três PDFs (`application/pdf`) e um ODT (`application/vnd.oasis.opendocument.text`). **Lacuna:** não há ingestão de PDF enviado em tempo de execução (upload, pasta arbitrária, URL). Só o manifesto versionado.

Atalho fora deste estágio: `edital-claro ask --fixture` chama `load_fiction_chunks` em `src/edital_claro/fixtures.py` e **não** passa por PDF/`pypdf`. Um único `Chunk` é montado a partir do Markdown rotulado `FICTÍCIO`.

### 2. Extração / parsing

| | |
|---|---|
| Componente | `_pdf_chunks` e `_odt_chunks` em `src/edital_claro/ingest.py` |
| Entrada | `Path` do arquivo + dict do documento no manifesto |
| Saída | Texto por página (PDF) ou por segmento entre `<text:soft-page-break/>` (ODT), mais linhas brutas para achar seção |

PDF: `pypdf.PdfReader`, `page.extract_text() or ""`. Se o manifesto traz `pages.count` inteiro e o PDF tem outro número de páginas, a ingestão levanta `ValueError`. ODT: `zipfile` lê `content.xml`, troca algumas tags por quebra de linha, remove o restante das tags e faz `html.unescape`. **Lacuna:** não há OCR, layout espacial, tabela estruturada nem parser de Markdown no corpus público.

### 3. Chunks e metadados

| | |
|---|---|
| Componente | `Chunk`, `_section_at_start`, `_meta` em `src/edital_claro/ingest.py` |
| Entrada | Texto da página/segmento + metadados do manifesto |
| Saída | `list[Chunk]`; páginas PDF vazias são puladas |

Cada página PDF vira no máximo um chunk (`location` `pdf:{n}`, `page=n`). Cada segmento ODT vira um chunk (`location` `odt-segment:{n}`, `page=None`). `section` é a seção **no início** do trecho: um título que só aparece no meio da página não rotula aquele chunk; ele pode rotular o seguinte via `carried`. Metadados `document_id`, `title`, URLs e `accessed_on` vêm do manifesto, não do PDF. Depois da lista, a função exige documento, localização, URLs, data e texto não vazio.

**Lacuna:** não há recorte por tokens, overlap entre páginas, embedding persistido no chunk, nem campo de score.

### 4. Indexação

| | |
|---|---|
| Componente | `rank_chunks` em `src/edital_claro/answer.py` (BM25); `cosine_rank` / `semantic_ranker` em `src/edital_claro/semantic.py` (opcional) |
| Entrada | `list[Chunk]` já em memória |
| Saída | Objeto `BM25Okapi` temporário, ou vetores calculados na hora |

`rank_chunks` tokeniza cada `chunk.text` (`[0-9A-Za-zÀ-ÿ]{4,}`, sem a lista `_STOP`) e constrói `BM25Okapi` **a cada chamada**. `edital-claro ingest --out` em `src/edital_claro/cli.py` grava JSONL, mas nenhum outro comando lê esse arquivo.

O ranker semântico, se carregado, embedda pergunta + todos os textos com ONNX (`Xenova/all-MiniLM-L6-v2` quantizado) ou tenta `sentence_transformers` primeiro. Vetores não são gravados.

**Lacuna:** não existe índice em disco, FAISS, SQLite, cache de embeddings nem recarga do JSONL. O “índice local” da spec (`docs/spec.md`) não tem componente correspondente além dessas estruturas em RAM.

### 5. Recuperação

| | |
|---|---|
| Componente | `rank_chunks` (padrão) ou ranker injetado; `ask` em `src/edital_claro/answer.py` |
| Entrada | Pergunta (`str`), chunks, `k` (padrão 3) |
| Saída | Até `k` chunks ordenados |

`ask` usa `ranker or rank_chunks`. `edital-claro ask` em `cli.py` chama `ask(question, chunks)` **sem** passar ranker semântico e **sem** flag `--retriever`. Só `edital-claro eval --retriever semantic` ou `--compare` injeta `semantic_ranker()`.

**Lacuna:** a consulta interativa do usuário não expõe recuperação semântica, mesmo com o extra instalado.

### 6. Montagem da resposta / abstenção

| | |
|---|---|
| Componente | `ask`, `_quote_from`, `_overlap` em `src/edital_claro/answer.py` |
| Entrada | Chunks ranqueados + pergunta |
| Saída | `AskResult` `answer` ou `abstain` |

Para cada chunk na ordem recuperada, `_quote_from` parte o texto em sentenças (`(?<=[\.!?])\s+`), escolhe a de maior overlap de tokens de conteúdo com a pergunta e exige overlap ≥ 2. Tokens do `title` e do `document_id` (hífens viram espaço) são excluídos do overlap. A sentença é normalizada e cortada em 280 caracteres. Esse quote **é** o `answer`. Não há LLM, template de síntese nem Ollama no código.

Se nenhum chunk produzir quote, status `abstain`, `reason` `nenhum trecho recuperado sustenta a pergunta`. Corpus vazio: `abstain` / `corpus vazio`. `require_valid_citations` recusa `answer` sem citações válidas.

**Lacuna:** spec menciona geração local opcional por Ollama; **não há** módulo, CLI nem dependência de LLM neste repositório.

### 7. Citação exibida

| | |
|---|---|
| Componente | `Citation`, `format_result`, `AskResult.to_dict` em `src/edital_claro/answer.py`; impressão em `src/edital_claro/cli.py` |
| Entrada | `AskResult` |
| Saída | Texto `Fonte:` / `Trecho:` ou `ABSTENÇÃO: …`; ou JSON se `--json` |

Factual: primeira linha = answer; depois `Fonte: {document_id} (p. {page}|location)` e `Trecho: {quote}`. Abstenção: `ABSTENÇÃO: {reason}`. A citação carrega `document_id`, `page`, `location`, `quote` — não imprime URL do manifesto na saída formatada (as URLs estão no chunk, não no `Citation`).

Ficha reproduzível (fixture, não ENAP): `docs/verificacao-consulta.md`.

## Where Things Live

| Caminho | Papel no fluxo |
|---|---|
| `data/corpus/manifest.json` | Inventário e proveniência |
| `data/corpus/*.pdf`, `*.odt` | Bytes de entrada |
| `src/edital_claro/ingest.py` | Parse, seção, `Chunk` |
| `src/edital_claro/answer.py` | BM25, quote, abstenção, citação |
| `src/edital_claro/cli.py` | `ingest` / `ask` / `eval` |
| `src/edital_claro/semantic.py` | Ranker opcional; **fora** de `ask` |
| `src/edital_claro/fixtures.py` | Atalho FICTÍCIO, sem PDF |
| `src/edital_claro/eval.py` | Métricas; reusa `ask` + ranker |
| `docs/verificacao-consulta.md` | Dois casos da saída citada |
| `docs/experimento-semantico.md` | Compare BM25 vs MiniLM (eval, não ask) |

## Gotchas

- `ask` e `eval` reprocessam PDF/ODT; o JSONL de ingestão não alimenta a consulta.
- Seção = início do span, não o último heading da página (correção da review da issue #2, no código).
- Overlap de quote ignora tokens do título; overlap só no título não vira resposta.
- BM25 não descarta score ≤ 0; um chunk com IDF negativo ainda pode ficar no top-k.
- Extra `semantic` baixa modelo; CI (`uv sync --frozen` + pytest) não instala o extra.

## Conferência contra o código

Rascunho inicial (a partir da spec/README) vs. o que o código faz. Correções aplicadas neste arquivo:

1. **“Índice local persistente”** — spec. Código: só `BM25Okapi` / vetores em RAM. Marcado como lacuna.
2. **“LLM / Ollama monta a resposta”** — spec. Código: o answer é o quote. Marcado como lacuna.
3. **Fluxo só PDF** — enunciado da issue. Código: ODT e fixture Markdown também. Incluídos sem fingir que são PDF.
4. **Ingest JSONL no caminho da consulta** — CLI tem `--out`. Código: `ask`/`eval` chamam `ingest_manifest` de novo. Marcado.
5. **`ask` usa MiniLM se o extra existir** — README fala do extra no eval. Código: `cli.py` `ask` não passa `ranker`. Marcado.
6. **Citação inclui URL** — chunk tem URL. `Citation` e `format_result` não. Texto ajustado.
7. **Chunk = janela de tokens** — código: uma página PDF ou um segmento ODT inteiro.

Nenhum componente extra foi inferido depois dessa passagem. Funções e campos citados existem nos arquivos da tabela.
