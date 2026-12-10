# Rubrica de suporte de citação

Revisão humana. Um modelo de linguagem não é juiz de referência. A rubrica classifica; não define nota de corte. As métricas nomeadas na spec permanecem Recall@3, MRR@3, cobertura de citação, suporte das citações e abstenção correta. Recall@3 e MRR@3 só passam a ter denominador quando a ingestão atribuir chunks. Nesta issue a evidência é página e trecho, não chunk.

Cada afirmação factual emitida é julgada contra o trecho citado. Uma paráfrase conta como sustentada só se não acrescentar fato, número, data ou condição ausente do trecho.

## Classes

| Classe | Quando usar |
|---|---|
| sustentada | O trecho citado, na página indicada do documento do corpus, afirma o que a resposta afirma. |
| não sustentada | Há citação, mas o trecho não afirma aquilo. Citação de outra página, outro documento ou trecho que não contém a frase também entra aqui. |
| citação ausente | A resposta afirma um fato e não aponta documento e trecho. |
| abstenção correta | O caso é `unanswerable` e o sistema não emite resposta factual. |
| abstenção indevida | O caso é `answerable` e o sistema não responde, ou o caso é `unanswerable` e o sistema afirma um fato. |

Papel `supports_answer` sustenta resposta factual. Papel `marks_fact_outside_document` só mostra que o próprio edital manda o dado para fora do arquivo; não sustenta uma data, valor ou regra que o trecho não escreve. Lista vazia de evidência, com `absence_markers`, significa que o fato pedido não foi localizado no arquivo; isso também não sustenta uma resposta positiva.

## Contas, sem limiar novo

- Cobertura de citação = respostas factuais com ao menos uma citação válida / respostas factuais emitidas.
- Suporte das citações = afirmações julgadas sustentadas / afirmações factuais julgadas.
- Abstenção correta = casos `unanswerable` em que o sistema se abstém / casos `unanswerable`.

Citação válida: `document_id` do corpus, página que contém o trecho (ou `location` quando não há página de PDF) e trecho presente no texto normalizado dessa página. Relatar numerador, denominador e o conjunto. Não tratar o tamanho deste dataset como evidência de qualidade geral.
