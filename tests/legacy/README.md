# Suíte legada — não coletada

Estes seis arquivos testam a arquitetura CrewAI que precedeu a migração para
LangGraph. Eles importam módulos que **não existem mais**:

| Arquivo | Importa |
|---|---|
| `test_crews.py` | `models.crew_outputs` |
| `test_crews_integration.py` | `crewai.tasks.task_output`, `crews.*` |
| `test_flow_manager.py` | `models.base`, `models.flow_models` |
| `test_langgraph_agents.py` | `langgraph_agents.question_agent`, `...answer_agent`, `...agent_factory` |
| `test_langgraph_workflow_integration.py` | classe `QuestaoFlow`, `langgraph_agents.*` |
| `test_state_validation.py` | `models.base`, `models.flow_models`, `models.final_output` |

Enquanto estavam em `tests/`, as seis falhas de importação interrompiam a
coleta inteira (`Interrupted: 6 errors during collection`) — o que impedia
`pytest` de ser gate de CI, por mais que os 35 testes vivos passassem.

Não foram apagados porque a decisão de descartar é do dono do repositório.
Foram movidos para cá e excluídos de `testpaths` no `pytest.ini`.

**Eles não são referência útil para a arquitetura atual**: testam crews,
agentes e um `FlowManager` que o `StateGraph` substituiu. A cobertura de teste
real virá dos ~2.500 linhas portadas do `oral_question_generation` a partir da
Fase 1 (ver `docs/tranferencia-subjetivas/PROGRESSO.md`).

Quando os testes portados estiverem no lugar, esta pasta pode ser removida.

## Segunda leva (18/08/2026) — testes que passavam sem testar nada

`test_migration_validation.py` e `test_imports.py` foram movidos numa auditoria
de qualidade da suíte. Eles não usavam `assert`: faziam `return True` ou
`return False`, e o pytest, ao ver retorno não-nulo, marcava o teste como
**passou** — emitindo apenas um `PytestReturnNotNoneWarning`.

Ao converter os `return` em `assert`, **13 dos 24 testes falharam**. O caso mais
claro é `test_models_preservation`, que importa `models.crew_outputs` e
`models.base` — módulos que não existem —, captura o `ImportError` e devolve
`False`. Ele afirmava o oposto da realidade e passava.

Eles inflavam a contagem da suíte sem verificar nada.

## Terceira leva (18/08/2026) — `test_migration_structural.py`

Encontrado ao rodar a suíte **dentro da imagem Docker**, que é onde o defeito
aparece: os testes usam `return all_found` em vez de `assert`, e a conversão da
segunda leva só tratou `return True` / `return False`.

Seis dos nove testes do arquivo eram vazios. Pior, `test_dockerfile_updated`
afirma um Dockerfile que **não deve mais existir** — ele exige
`COPY src/ /app/`, `RUN mkdir -p /app/debug_logs` e um `VOLUME` de um caminho
só, todos anteriores à imagem atual, que roda como usuário não-root, cria os
diretórios com `install -d --owner app` e é multi-estágio.

Um teste que exige a versão antiga da infraestrutura é pior que nenhum: se
alguém o "consertasse" fazendo-o passar, reverteria as melhorias.
