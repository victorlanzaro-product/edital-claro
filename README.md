# Edital Claro

Projeto de portfólio que demonstra um pipeline Python de RAG sobre um corpus pequeno de editais públicos: ingestão rastreável, recuperação BM25 (com opção semântica local), respostas com citações e uma suíte de evals reproduzível.

## O que este projeto prova
- Python empacotado e tipado, CLI, testes automatizados e CI.
- RAG com metadados e citações verificáveis.
- Evals de recuperação, suporte de citação e abstenção, com baseline e denominadores explícitos.
- Decisões de custo/privacidade: sem API paga, sem credenciais e com geração local opcional.

## O que não prova
Não é aconselhamento sobre concursos, não cobre todos os editais e não demonstra uso por pessoas ou eficácia em produção. As métricas se aplicam apenas ao corpus e às perguntas versionadas.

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

`uv run pytest` cobre parsing, metadados, citação quebrada e pergunta sem suporte. Ficha para repetir: `docs/verificacao-consulta.md`. `edital-claro eval` ainda não existe.

## Dados e fontes
Veja `data/README.md` para URLs, datas de acesso, termos de uso, versões, páginas e perguntas de avaliação. Não adicione dados privados.

## Reproduzir
A ingestão e a consulta acima não baixam modelo e não usam chave. Eval comparado ainda não existe. Não exponha credenciais.

## Limitações e segurança
Citações podem estar erradas; confira o documento original. Texto recuperado é dado não confiável. O sistema deve se abster sem suporte.
