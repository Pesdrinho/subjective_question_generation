# Prompt de continuação

Cole o bloco abaixo numa sessão nova, a partir da raiz do repositório.

---

```
Continue a migração de fontes jurídicas oficiais neste repositório. O trabalho
está em andamento no branch `feature/fontes-juridicas-lastro-evidencia` (22
commits) e as fases F0 a F7 estão entregues.

LEIA PRIMEIRO, nesta ordem:
1. docs/tranferencia-subjetivas/PROGRESSO.md — o ledger de auditoria. Tem o
   estado de cada entrega, o painel de métricas com 4 medições, as decisões
   tomadas e uma seção "Desvios do documento de transferência" que explica
   onde a implementação divergiu da especificação e por quê. Não reverta esses
   desvios sem ler o motivo.
2. docs/tranferencia-subjetivas/04-validacao-e-auditoria.md §2 — especifica os
   gates da F8.
3. `git log --oneline main..HEAD` — as mensagens de commit carregam o
   raciocínio de cada decisão.

O QUE FALTA

F8 — Gates em modo observação (próxima fase)
  - Gate de norma revogada e gate de lastro: calculam e REGISTRAM, sem
    bloquear. Três decisões herdadas do doc 04 §2: não bloqueante de
    propósito; aprovação por ausência de dado é registrada como tal ("nenhuma
    consulta de vigência nesta geração"); só a revogação TOTAL do artigo
    reprova (revogar um inciso não invalida o caput).
  - Risco a mitigar, do próprio plano: `document_scope_validator` retorna
    `is_valid=True` com zero issues quando o texto de suporte está vazio. Um
    gate que não mede nada e reporta verde é o pior desfecho possível.
    Substituir esse retorno antecipado por uma issue explícita
    `lastro_ausente`, com teste que afirma *warning*, não *pass*.
  - Os dados já sugerem a decisão de política: ZERO dispositivos revogados em
    três lotes de dez. O gate deve nascer e permanecer em observação — não há
    sinal que justifique bloquear.

F9 — Medição final e decisão de política
  - Re-rodar `python scripts/harness_baseline.py --out
    docs/tranferencia-subjetivas/baseline/final.json --rotulo final` e
    preencher o painel do PROGRESSO.md.
  - Decidir `EVIDENCE_POLICY`: migrar de `corpus_anchored` para `strict` só
    quando a taxa de bundles com âncora oficial passar de ~80% em execução
    real. Hoje está em 60% (6 de 10 execuções produziram âncora), então NÃO
    migre ainda — migrar cedo transforma indisponibilidade de fonte em falha
    total de geração.
  - Comparação entre modelos (doc 06 §7): 4 questões em 3 candidatos, ~US$
    1,50. Registrar por modelo DOIS eixos — qualidade E taxa de execução
    bem-sucedida. Um modelo excelente que falha um terço das vezes não serve
    para uma etapa sem substituto.

F4.5 — `context_ready` como gate (decidir, não implementar às cegas)
  Hoje é calculado e registrado sem bloquear, de propósito. Só vire gate depois
  de olhar a série histórica no painel.

F10 — Agente avaliador
  Fora do escopo por decisão do usuário (registrada no PROGRESSO.md §4).
  Especificado em docs/tranferencia-subjetivas/05-agente-avaliador.md.

AJUSTE CONHECIDO, ainda não feito
  A métrica `jurisprudencia_recuperada_usada` usa limiar de 33% de sobreposição
  de vocabulário entre a âncora e o `texto_apoio`. Isso foi calibrado para
  `padrao`. Para `peca` mede a coisa errada: a consulta é processual por
  desenho, então a âncora informa o cabimento e o rito enquanto o texto de
  apoio narra os fatos — os dois piores casos da última medição (8%) são ambos
  peça. A adesão que importa em peça é entre a âncora e o COMANDO, não entre a
  âncora e a narrativa. Não foi corrigido para não mexer na régua no mesmo lote
  em que ela foi usada.

RESTRIÇÕES QUE VÃO MORDER SE IGNORADAS

Estado do LangGraph — três pontos, todos obrigatórios juntos:
  Todo campo novo precisa (1) ser declarado em `FlowState`, (2) entrar no dict
  `updates` do nó que o modifica, e (3) ter entrada em
  `get_step_requirements()`. Faltando (1) ou (2) o LangGraph DESCARTA a escrita
  em silêncio; faltando (3) o wrapper levanta KeyError. Há testes de plumbing
  em `tests/test_verificar_legislacao.py::TestPlumbingDoGrafo` que servem de
  modelo.

O bundle NÃO trafega no estado.
  Decisão de arquitetura registrada. Cada nó serializa o estado inteiro e o
  `track_state` grava em disco a cada nó; um bundle de 50-250 KB de inteiro
  teor seria serializado e gravado dez vezes num volume de logs. O bundle é
  persistido uma vez em `RESEARCH_CACHE_DIR/contextos/` e o estado carrega só
  `material_ancora` renderizada e `resumo_evidencia`.

`MINIMO_PALAVRAS_CONTEUDO` (=100) não pode ser alterada.
  Ela governa se um ITEM tem texto bastante para valer como fundamento
  (`content_verified`). O lastro do BUNDLE é outro juízo, com pisos por
  modalidade (400/600/800) em `lastro_minimo()`. São duas coisas distintas que
  por acaso se medem na mesma unidade.

Duas funções chamadas `extrair_citacoes` no repo de origem, já renomeadas aqui:
  `extrair_citacoes_de_norma` (só normas, `CitacaoNorma`, em
  `research/sources/senado_legis.py`) e `extrair_citacoes_do_texto` (toda
  citação, `CitacaoEncontrada`, em `utils/citation_validator.py`). Não são
  intercambiáveis.

Prompts:
  `formatar_prompt_com_validacao` LEVANTA em variável declarada e ausente,
  IGNORA em silêncio variável extra, e um `{placeholder}` no corpo que não é
  declarado nem passado vira KeyError na formatação. Ao editar template,
  altere `input_variables` E o corpo na MESMA edição. `PROMPT_QUESITOS_VARIAVEIS`
  nos 8 arquivos é CÓDIGO MORTO — o prompt vivo de quesitos está em
  `flow/etapas/gerar_quesitos.py`.

Testes:
  - `tests/conftest_rede.py` tem duas fixtures `autouse`: cache de fontes
    isolado (sem ela, um mock gravado é servido a todos os testes seguintes e
    sobrevive à sessão) e backoff de retry anulado.
  - Use `respx` para fontes HTTP. NUNCA bata na jurisprudencias.ai em teste: a
    cota do plano gratuito é de 5 buscas por dia.
  - Marcadores `network` e `llm` são excluídos no CI.
  - `etapas/__init__.py` reexporta os nomes e SOMBREIA os submódulos: para
    fazer monkeypatch, use `importlib.import_module(...)`, não
    `from ... import x`.

Cuidado com testes que passam sem testar nada.
  Já apareceram TRÊS levas, todas com `return` em vez de `assert` — o pytest
  trata retorno não-nulo como sucesso. Ao converter, 13 de 24 falharam numa
  delas. Se escrever teste novo, use `assert`. Vale considerar um hook que
  rejeite `return` não-nulo em função `test_*`.

CI:
  `docker build --target testing` roda ruff e pytest num `RUN`, então falha de
  teste falha o build. Rode isso antes de considerar qualquer fase pronta — foi
  ele que pegou dois defeitos que a suíte local não pegava.

MÉTODO

- Preencha o PROGRESSO.md ao término de cada entrega, não antes. A coluna
  "Evidência" aponta para artefato verificável (JSON do harness, saída de
  teste, hash de commit), não texto livre.
- Registre desvios da especificação na seção 5, com o motivo.
- Meça antes e depois com o mesmo comando. O painel de métricas é o que
  demonstra o valor do trabalho.
- Rode `pytest -m "not network and not llm"` e `ruff check src tests scripts`
  antes de cada commit.
- Não dispare `/ultrareview` nem `/code-review ultra` — são acionados pelo
  usuário e cobrados à parte.

Comece pela F8. Antes de implementar, leia o PROGRESSO.md e me diga o que
entendeu do estado atual e qual a sua ordem de ataque.
```
