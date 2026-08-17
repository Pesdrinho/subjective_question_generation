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
