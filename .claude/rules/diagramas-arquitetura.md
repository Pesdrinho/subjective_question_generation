# Diagramas de arquitetura: referência obrigatória

`docs/arquitetura/` guarda o mapa do sistema, desenhado a partir do código. Antes de mexer em
qualquer área abaixo, leia a página correspondente. O HTML é legível como texto: as tabelas e
legendas trazem o mesmo conteúdo dos desenhos.

| Página | O que cobre | Leia antes de mexer em |
|---|---|---|
| `01-macro-geracao.html` | os 11 nós do grafo: ordem, o que cada um grava, o que chama fora do processo, o que faz ao falhar | `flow/questao_flow.py`, `flow/etapas/*`, `flow_executor.py`, `FlowState` em `models/schemas.py` |
| `02-micro-agentes-ia.html` | as 5 chamadas de LLM da geração: prompt, entradas, bloco de evidência por etapa, tratamento da saída, retry | `question_config/`, `question_config/blocos_evidencia.py`, `utils/llms.py`, `flow/resiliencia.py` |
| `03-sistema-completo.html` | rotas da API, container, volumes, serviços externos, pipeline de entrega, fluxo de correção | `api.py`, `grading/`, `research/sources/`, `tools/`, `docker-compose.yml`, `Dockerfile`, `.github/workflows/` |
| `index.html` | índice e achados abertos do mapeamento | — |

Os caminhos de código são relativos a `src/subjective_question_generation/`, exceto os da raiz.

## Ao trabalhar nessas áreas

- Ao apresentar um plano ou um resultado, cite a página e a parte do desenho que a tarefa toca.
- Se o código divergir do diagrama, vale o código. Aponte a divergência ao usuário e não corrija
  nenhum dos dois por conta própria.
- Os achados listados em `index.html` são decisões em aberto. Não os corrija de passagem.

## O que não muda sem pedido explícito

1. **A arquitetura desenhada:** ordem e quantidade de nós, quais etapas chamam LLM e com qual
   modelo, quais variáveis entram em cada prompt, o ponto de congelamento do contexto, as rotas, os
   volumes, os serviços externos e o pipeline de entrega.
2. **Os próprios diagramas:** qualquer arquivo em `docs/arquitetura/`.

Se uma dessas mudanças for necessária para cumprir outra tarefa, **pare antes de editar**. Explique
em linguagem simples, em duas ou três frases: o que muda, por que é necessário e que parte do
diagrama passa a ficar diferente. Só siga depois que o usuário aprovar.

Não contam como mudança de arquitetura: ajustar a redação de um prompt, corrigir um defeito dentro
de uma etapa sem mudar o que ela lê e grava, e escrever testes.

## Depois de uma mudança aprovada

Se a mudança deixar um diagrama errado, proponha a atualização com a mesma regra: explicação curta e
aprovação antes. Ao atualizar, troque o commit e a data no topo da página.

## Nunca

- Criar `.md` dentro de `docs/`. O `scripts/vectorize_legal_docs.py` vetoriza `docs/**/*.md`, e
  um documento técnico acabaria na base jurídica. A documentação de arquitetura é HTML por isso.
- Adicionar script ou dependência externa às páginas. Elas abrem direto do disco, com
  `estilo.css` e SVG escrito à mão.
