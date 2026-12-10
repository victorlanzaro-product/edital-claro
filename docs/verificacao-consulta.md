# Ficha de verificação — consulta com citação

Área: resposta extrativa com BM25. Corpus desta ficha: o edital **fictício** em `data/fixtures/edital-ficticio-v1.md`. Não usa o corpus público da ENAP. Helena pode repetir os dois casos sem ler o código.

## O que existe
- Comando `edital-claro ask` na raiz do repositório, após `uv sync`.
- Toda resposta factual precisa de citação cujo trecho exista no chunk apontado.
- Sem trecho que sustente a pergunta, a saída começa com `ABSTENÇÃO`.

## Como chegar
Na raiz, com o SHA desta PR:

```bash
uv sync
```

## Casos

### 1. Pergunta respondível

Pergunta:

```text
A inscrição no Edital Municipal de Exemplo nº 00/2099 é gratuita?
```

Comando:

```bash
uv run edital-claro ask --fixture data/fixtures/edital-ficticio-v1.md --question "A inscrição no Edital Municipal de Exemplo nº 00/2099 é gratuita?"
```

Resultado esperado: uma resposta factual que contenha o trecho abaixo, com fonte `edital-ficticio-v1` e página 1.

Trecho de referência:

```text
A inscrição é gratuita e feita apenas pelo sítio municipal até 31 de janeiro de 2099.
```

### 2. Pergunta sem suporte

Pergunta:

```text
Qual é o valor da taxa de inscrição em reais no Edital Municipal de Exemplo nº 00/2099?
```

Comando:

```bash
uv run edital-claro ask --fixture data/fixtures/edital-ficticio-v1.md --question "Qual é o valor da taxa de inscrição em reais no Edital Municipal de Exemplo nº 00/2099?"
```

Resultado esperado: abstenção. O arquivo fictício não informa taxa em reais; não há trecho sustentador.

## O que costuma enganar
- Tratar o edital fictício como documento oficial.
- Aceitar uma resposta sem a linha `Fonte:` e `Trecho:`.
- Inferir a taxa a partir de «gratuita».
