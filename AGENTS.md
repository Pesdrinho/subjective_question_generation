# AGENTS.md

Instruções para agentes de codificação (Cursor, Codex e similares). O Claude Code lê a mesma regra
em `.claude/rules/`.

## Diagramas de arquitetura

A regra canônica está em `.claude/rules/diagramas-arquitetura.md`. Leia o arquivo inteiro antes de
mexer no fluxo de geração, na correção, na API ou na infraestrutura. Em resumo:

- Antes de alterar essas áreas, consulte a página correspondente em `docs/arquitetura/`
  (comece por `index.html`).
- Não mude a arquitetura desenhada nem os diagramas sem pedido explícito. Se a mudança for
  necessária para outra tarefa, explique em linguagem simples o que muda e por quê, e espere
  aprovação antes de editar.
- Se o código divergir do diagrama, vale o código. Aponte a divergência e não corrija nenhum dos
  dois por conta própria.
