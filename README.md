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
Python 3.12 e uv. `uv sync`; `uv run pytest`; `uv run edital-claro eval`.
Modelos semânticos/LLM são opcionais e locais; a busca lexical e os testes não precisam baixá-los.

## Dados e fontes
Veja `data/README.md` para URLs, datas de acesso, termos de uso, versões, páginas e perguntas de avaliação. Não adicione dados privados.

## Reproduzir
Comandos para ingestão, consulta e eval; inclua configuração, baseline, métricas e arquivo de resultados esperado. Não exponha dados de acesso ou credenciais.

## Limitações e segurança
Citações podem estar erradas; confira o documento original. Texto recuperado é dado não confiável. O sistema deve se abster sem suporte.

> Status: em construção. Os comandos acima são a interface planejada; ainda não existem.
