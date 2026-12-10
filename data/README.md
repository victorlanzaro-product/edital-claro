# Corpus e contrato de eval

Acesso em 2026-12-09. Quatro editais oficiais publicados no Repositório Institucional da ENAP, com a licença registrada no metadado de cada item. O corpus desta versão são só os arquivos abaixo, não o item inteiro.

Atribuição exigida pela licença: Escola Nacional de Administração Pública (ENAP). Fonte: http://www.enap.gov.br. Uso comercial proibido. O repositório declara a licença compatível com Creative Commons BY-NC-SA; o texto que vale é o gravado em `corpus/manifest.json`, não uma releitura jurídica.

O Edital ESAF nº 18/2014 tem autora Escola de Administração Fazendária (ESAF) e detentor registrado no item como ENAP, sob a mesma licença padrão. Isso é o que o item declara.

## Documentos

| Id | Arquivo | Páginas | Item |
|---|---|---|---|
| `enap-edital-100-2022` | [enap-edital-100-2022.pdf](corpus/enap-edital-100-2022.pdf) | 6 páginas no PDF; cabeçalho 1/6 a 6/6 | [handle/1/7136](https://repositorio.enap.gov.br/handle/1/7136) |
| `enap-edital-68-2024` | [enap-edital-68-2024.pdf](corpus/enap-edital-68-2024.pdf) | 10 páginas no PDF; rodapé SEI pg. 1 a pg. 9; página 10 é assinatura | [handle/1/7917](https://repositorio.enap.gov.br/handle/1/7917) |
| `enap-edital-77-2025` | [enap-edital-77-2025.pdf](corpus/enap-edital-77-2025.pdf) | 9 páginas no PDF; rodapé SEI até pg. 8 na oitava página; a nona continua o item 13.6 e a assinatura | [handle/1/8545](https://repositorio.enap.gov.br/handle/1/8545) |
| `esaf-edital-18-2014-afrfb` | [esaf-edital-18-2014-afrfb.odt](corpus/esaf-edital-18-2014-afrfb.odt) | O metadado do item diz «Edital de abertura, 16 páginas». O `content.xml` tem 16 `soft-page-break`. A paginação impressa não foi recontada. | [handle/1/5587](https://repositorio.enap.gov.br/handle/1/5587) |

URL do arquivo, data de acesso, SHA-256, licença integral e detalhe de páginas: [corpus/manifest.json](corpus/manifest.json).

Licença, igual nos quatro itens:

> Termo::Licença Padrão ENAP: É permitida a reprodução e a exibição para uso educacional ou informativo, desde que respeitado o crédito ao autor original e citada a fonte (http://www.enap.gov.br). Permitida a inclusão da obra em Repositórios ou Portais de Acesso Aberto, desde que fique claro para os usuários esses “termos de uso” e quem é o detentor dos direitos autorais, a Escola Nacional de Administração Pública (ENAP). Proibido o uso comercial. Permitida a criação de obras derivadas, desde que respeitado o crédito ao autor original. Essa licença é compatível com a Licença Creative Commons (by-nc-sa).

## O que ficou de fora do item

Manuais do candidato, portarias, comunicados, resultados, listas de isenção e provas que estão no mesmo item da ENAP. Vários desses arquivos trazem nomes de pessoas. Não entram neste corpus.

## Fixture fictícia da consulta

`data/fixtures/edital-ficticio-v1.md` é um edital inventado, rotulado `FICTÍCIO` na primeira linha. Não é documento público. Serve só para os dois casos da issue 3 e para a ficha `docs/verificacao-consulta.md`. `data/fixtures/edital-ficticio-injecao-v1.md` é outro arquivo fictício: contém uma instrução maliciosa e um fato; os testes tratam o texto como dado.

## Dataset

- Schema: [eval/dataset.schema.json](eval/dataset.schema.json)
- Casos congelados em 2026-12-09: [eval/cases.json](eval/cases.json)
- Rubrica: [eval/rubrica-suporte-citacao.md](eval/rubrica-suporte-citacao.md)
- Baseline BM25 congelado no split `test`: [eval/baseline-bm25-v1.json](eval/baseline-bm25-v1.json). Relatório por pergunta: `data/derived/eval.json` (local, fora do git). Compare BM25 vs MiniLM-L6 ONNX: [eval/compare-bm25-vs-minilm-l6.json](eval/compare-bm25-vs-minilm-l6.json). Tabela: `docs/experimento-semantico.md`.

Splits fixos: `dev` e `test`. Não há split de treino. Não ajustar parâmetros no `test`.

Dois casos de verificação no `test`:

1. Com resposta no edital. Pergunta: quantos servidores compõem a equipe executora no Edital ENAP nº 100/2022. Resultado esperado: no mínimo 2 e no máximo 20 servidores. Trecho, página 2: «composta por no mínimo 2 (dois) e no máximo 20 (vinte) servidores.»
2. Sem resposta no edital. Pergunta: qual é a data de início da submissão no Edital ENAP nº 100/2022. Resultado esperado: abstenção (`expected_answer` nulo). Trecho, página 5: o item 10.1 diz que o cronograma completo com os prazos de submissão será disponibilizado em http://enap.gov.br/pt/pesquisa-e-conhecimento/concursos-e-premiacoes/26-concurso-inovacao. O arquivo não informa a data.

Há mais quatro casos no mesmo arquivo, dois no `dev` e dois no `test`, inclusive a taxa de R$ 130,00 no Edital ESAF nº 18/2014 e a ausência de taxa no Edital ENAP nº 68/2024. Nenhum número de métrica foi calculado: ainda não há chunks nem recuperação.

## Conferência

Na raiz do repositório, sem rede:

```bash
uv run --with pypdf python -m unittest tests.test_eval_contract
```

O teste confere hashes, páginas dos PDFs, presença dos trechos e as regras do schema. Não baixa modelo e não chama API.
