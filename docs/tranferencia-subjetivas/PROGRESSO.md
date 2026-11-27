# PROGRESSO — Fontes jurídicas oficiais e lastro de evidência

Documento vivo. **Preenchido ao término de cada entrega**, não antes.

Acompanha a implementação, no `subjective_question_generation`, do que foi
construído e medido no `oral_question_generation` entre 30/07 e 14/08/2026 e
está especificado nos documentos 01–07 desta pasta.

- **Branch:** `feature/fontes-juridicas-lastro-evidencia`
- **Início:** 2026-08-17
- **Repositório de origem:** `/Users/pedrofernandes/Documents/GitHub/oral_question_generation`

Regra de preenchimento: a coluna **Evidência** aponta para um artefato
verificável — JSON do harness, saída de teste, hash de commit. Não é campo de
texto livre. Uma entrega sem evidência fica `em andamento`, não `concluído`.

---

## 1. Ledger de entregas

Status ∈ `pendente` · `em andamento` · `concluído` · `bloqueado` · `revertido`

### F0 — Higiene, instrumentação e linha de base

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F0.0 | Ledger `PROGRESSO.md` | concluído | 2026-08-17 | — | n/a | este arquivo |
| F0.1 | Pinar dependências + `[tool.ruff]` | concluído | 2026-08-17 | — | `ruff check src scripts tests` → *All checks passed* | ver nota F0.1 abaixo |
| F0.2 | Corrigir `pytest.ini` (commit próprio) | concluído | 2026-08-17 | — | `pytest` → **35 passed**, 0 erro de coleta | ver nota F0.2 abaixo |
| F0.3 | `RetryPolicy` nos 4 nós gerativos | concluído | 2026-08-17 | — | `tests/test_resiliencia.py` → **20 passed**; suíte → **55 passed** | ver nota F0.3 abaixo |
| F0.4 | Degradação de `realizar_pesquisa` + captura de tokens | concluído | 2026-08-17 | — | `test_uso_tokens.py` (7) + `test_degradacao_pesquisa.py` (8); suíte → **70 passed** | geração real medida, ver nota F0.4 |
| F0.5 | Harness de medição | concluído | 2026-08-17 | — | smoke 1/1 · suíte **72 passed** | `scripts/harness_baseline.py` |
| F0.5b | **Baseline de 10 gerações** | concluído | 2026-08-17 | `4d71ef2` | 10/10 sucesso | [`baseline/f0.json`](baseline/f0.json) |
| F0.6 | CI: `ruff` + `pytest` dentro da imagem | concluído | 2026-08-18 | — | build do estágio `testing`: ruff limpo + **295 passed** | ver nota F0.6 |
| F0.7 | Migrar embeddings para o OpenRouter | concluído | 2026-08-17 | — | suíte **72 passed**; embedding gerado sem `OPENAI_API_KEY` | ver nota F0.7 |
| F0.8 | **Corrigir a busca vetorial** | concluído | 2026-08-17 | — | `test_busca_vetorial_config.py` → **14 passed** (1 de rede) | 7–9 refs/disciplina, antes 0 — ver nota F0.8 |

**Nota F0.1.** Pins aplicados: `langgraph>=1.0.8,<2`, `httpx>=0.28.1,<0.29`,
`pytest>=9,<10`; acrescentados `pytest-asyncio`, `respx`, `ruff`. Removidos por
não serem importados em lugar nenhum: `crewai`, `qdrant-client`,
`beautifulsoup4`, `aiofiles`, `regex`, `python-multipart`, `langchain`,
`langchain-community`. Acrescentado `openai`, que **é** importado três vezes e
não estava declarado — vinha só por transitividade.

Duas remoções acopladas, que valem registro:

- `langchain-google-genai` saiu junto com o import morto de
  `ChatGoogleGenerativeAI` em `utils/llms.py:16`. Os dois modelos falam com o
  Gemini via OpenRouter (API compatível com a da OpenAI), então usam
  `ChatOpenAI`. A dependência era pesada e o pin declarado (`<3.0.0`) já estava
  violado pela 4.2.0 instalada.
- `[tool.setuptools.packages.find]` era configuração morta — o backend de build
  é `hatchling`. Substituído por `[tool.hatch.build.targets.wheel]`.

Ruff: 576 achados iniciais → 0. Duas exclusões deliberadas do ruleset, para não
transformar higiene em churn que colide com todas as fases seguintes:
`UP` (pyupgrade, 223 achados de reescrita de anotação) e `ruff format`
(reformataria 52 arquivos). Ambos cabem como commit mecânico próprio, depois.
A suíte legada (10 dos 16 arquivos importam módulos inexistentes e nem são
coletados) ficou em `per-file-ignores` até ser substituída pelos testes
portados do repo oral.

**Nota F0.2.** O arquivo usava `[tool:pytest]`, que só é válido em `setup.cfg`.
Em `.ini` o pytest procura `[pytest]`, não achava, e resolvia a configuração
como `{}` — **em silêncio**. Na prática `testpaths`, `addopts`,
`--strict-markers` e os cinco markers estavam inativos, e o `pytest -m unit`
documentado no `CLAUDE.md` não casava teste nenhum.

Antes: `35 tests collected, 6 errors` → `Interrupted: 6 errors during collection`.
Depois: `35 passed`, zero erro. Confirmado que a config está ativa pela
primeira vez: `configfile: pytest.ini`, `testpaths: tests`,
`asyncio: mode=Mode.AUTO`, e os markers aparecem em `pytest --markers`.

Seis arquivos de teste foram movidos para `tests/legacy/` (com README
explicando cada um). Eles testam a arquitetura CrewAI anterior e importam
módulos que não existem mais — `models.base`, `models.flow_models`,
`langgraph_agents.*`, `crews.*`, a classe `QuestaoFlow`. **Não foram
apagados**: descartar é decisão do dono do repositório. Enquanto estavam em
`tests/`, as seis falhas de importação interrompiam a coleta inteira, o que
impedia `pytest` de ser gate de CI.

> **Atualização de 19/08/2026 — `tests/legacy/` foi apagado.** Decisão do
> usuário, tomada na limpeza pós-F9. Saíram com ele os três módulos que só a
> suíte legada mantinha vivos (`flow/flow_manager.py`,
> `utils/crew_helpers.py`, `question_config/simple_prompt_selector.py`), mais
> os dois imports mortos do `conftest.py`, a fixture `flow_manager_mock` e as
> exclusões correspondentes em `pytest.ini` e `pyproject.toml`. Verificado
> antes: nenhum teste ativo usava as fixtures, e nenhum módulo de produção
> importava os três. Recuperável pelo histórico do git.

Acrescentados dois markers que a migração vai usar: `network` (precisa de rede)
e `llm` (consome cota), para que o CI possa excluí-los por padrão.
`--disable-warnings` foi removido de propósito — era ele que escondia os avisos
de depreciação, incluindo o `asyncio.get_event_loop()` dentro de corrotina em
`flow_executor.py:224` que a F0.5 vai corrigir.

**Nota F0.3.** `flow/resiliencia.py` novo, com `erro_transitorio` e
`POLITICA_GERACAO` (3 tentativas, backoff de 2 s dobrando até 30 s, com
jitter). Aplicada só a `gerar_texto_apoio`, `gerar_perguntas`,
`gerar_resposta` e `gerar_quesitos`. Os determinísticos ficam de fora: eles
falham por dado faltando, e repetir não traz o dado de volta.

Uma descoberta que justifica o classificador customizado: o
`default_retry_on` do LangGraph devolve **`True` para qualquer exceção fora da
lista de erros de programação** — e `openai.BadRequestError` não está nessa
lista. Sem tratamento explícito, um HTTP 400 seria repetido três vezes sempre
com o mesmo desfecho. É a falha que o doc 03 §4.0 descreve como a causa da
reversão da troca de modelo no serviço oral.

A classificação usa o status HTTP quando o cliente o expõe (`.status_code` ou
`.response.status_code`), e só cai para casamento de texto quando não há
código: 4xx não repete, 429 repete (é sobre ritmo, não sobre conteúdo), 5xx
repete. Marca de texto trata os dois casos que nenhum código cobre — resposta
vazia com HTTP 200, típica dos modelos com raciocínio interno, e chave/cota
inválidas.

Cada decisão é registrada em log, com o motivo. Retry silencioso esconde
provedor degradando, que é exatamente o dado de que a comparação entre modelos
da F9 depende.

Verificação: 20 testes, incluindo dois comportamentais que rodam um grafo real
e provam que o LangGraph **consulta** o classificador — falha transitória é
repetida até ter sucesso (3 chamadas), erro permanente falha na primeira (1
chamada). Configurar o `retry_policy` e conferir que ele está lá não prova que
ele age.

**Nota F0.4.** Duas entregas.

*Captura de tokens.* `utils/uso_tokens.py` novo, com `ContextVar` — não
singleton de módulo, para não repetir o defeito do `state_tracker`, que
embaralha o rastro de duas gerações concorrentes (e a API já permite duas em
voo). Lê `usage_metadata` e cai para `response_metadata['token_usage']` quando
o provedor não preenche o primeiro; o OpenRouter oscila entre os dois conforme
o modelo roteado. Quando **nenhum** dos dois vem, registra a lacuna em log —
uma contagem que zera em silêncio vira "custo zero" no relatório. O consumo
entra em `FlowResult.uso_tokens`, **inclusive no caminho de erro**: uma geração
que falhou no meio já consumiu token, e esconder isso subestima o lote.

Primeira medição real do repositório (Direito Civil, `padrao`, 28,1 s):

| Etapa | Entrada | Saída | Tempo |
|---|---:|---:|---:|
| `gerar_texto_apoio` | 2.153 | 350 | 4,8 s |
| `gerar_perguntas` | 1.956 | 281 | 3,5 s |
| `gerar_resposta` | 3.151 | 939 | 8,9 s |
| `gerar_quesitos` | 894 | 36 | 1,7 s |
| **total** | **8.154** | **1.606** | **28,1 s** |

> **Correção à projeção de custo.** O doc 06 §1 estimou 38.000 entrada / 5.500
> saída por geração subjetiva, sem medição ("o campo `tokens_utilizados` está
> `None` em todas as saídas"). O real é ~4,5× menor. A estimativa era
> conservadora na direção certa, mas o orçamento de US$ 60 tem folga bem maior
> do que se supunha. Refazer a conta ao fim da F6, quando a âncora e a
> legislação verificada passarem a viajar nos quatro prompts — é exatamente aí
> que a entrada deve crescer.

*Degradação.* A etapa re-levantava a exceção e derrubava a geração inteira.
Ao corrigir, **o diagnóstico do plano estava incompleto**: o `except` externo
(`realizar_pesquisa.py:206`) é praticamente inalcançável, porque os `try`
internos já capturam Supabase e busca web. Quem de fato dispara numa falha do
Supabase é o `except` interno — e ele degradava **em silêncio**, sem registrar
nada. A correção foi aplicada nos três pontos.

O contexto de fallback também mudou. Ele dizia:

```
Nota: Busca vetorial indisponível.
Contexto relevante para {disciplina}:
- Legislação aplicável
- Jurisprudência recente
- Doutrina consolidada
```

Isso é um convite a preencher de memória — a lição 1 do doc de transferência,
que produz exatamente a citação inventada. Agora o retorno é instrução de
escopo explícita: não citar acórdão nem número de processo, não inventar
artigo, tratar pelo regime geral.

`FlowState.fontes_com_falha` foi declarado aqui (e não só na F2a) porque a
degradação precisa de onde ser registrada. Plumbing completo: campo no schema,
chave no `updates` do nó e entrada em `get_step_requirements()` — os três, sob
pena de o LangGraph descartar a escrita em silêncio. Há teste para cada um dos
três, mais um de round-trip `model_dump()` → `FlowState(**d)`.

**Nota F0.5 — a busca vetorial está fora do ar, e ninguém sabia.**

`scripts/harness_baseline.py` roda a matriz de 8 configurações e grava JSON
comparável, com `revisao_git` e as métricas de forma, custo e lastro. As
métricas que dependem de módulos ainda não portados devolvem **`None`, não
zero**: `None` é "não medido", zero é "medido e deu zero", e confundir os dois
faria a linha de base parecer melhor do que é.

Na primeira execução do harness, `referencias_rag` veio **0**. Investigado:

```
Error code: 429 — 'You have no credits remaining.'
type: insufficient_quota · code: credit_balance_exhausted
```

A `OPENAI_API_KEY` serve **apenas aos embeddings** (`text-embedding-3-large`).
Sem crédito, toda busca vetorial falha, e o RAG contribui **nada** em toda
geração. O `OPENROUTER_API_KEY` está normal — por isso as questões continuam
sendo geradas, e por isso o problema passava despercebido.

Por que ninguém sabia: a `SupabaseVectorTool` **não levanta exceção** — devolve
a falha embutida na string de resultado. E `realizar_pesquisa` só preservava
essa string quando havia documento novo (`if novos:`), de modo que uma falha
total **descartava a própria mensagem de erro**. O resultado era contexto
vazio, zero referências, nenhum log de falha e status `success`.

Corrigido: a detecção passou para dentro do laço, por consulta, onde o erro
ainda existe. Hoje o estado registra

```
busca_vetorial[1] -> Erro na busca vetorial Supabase para '...': Error code: 429 ...
busca_vetorial[2] -> Erro na busca vetorial Supabase para '...': Error code: 429 ...
```

> **Consequência para o projeto.** Hoje as questões repousam só em busca web
> (Serper) e conhecimento pré-treinado. Isso é um ponto de partida pior do que
> o plano supunha — e reforça a tese das fontes oficiais. Mas também significa
> que **medir a linha de base agora mediria um sistema quebrado**, e a
> comparação "depois" ficaria lisonjeira pelo motivo errado. A F0.5b fica
> bloqueada até a chave ter crédito.

**Nota F0.7 — tudo pelo OpenRouter, e a causa raiz do RAG morto.**

Decisão do usuário em 17/08/2026: **toda chamada a modelo passa pelo
OpenRouter; nada de acesso direto ao serviço da OpenAI.**

Verificado antes de executar: o OpenRouter expõe `/api/v1/embeddings` com
contrato compatível com o da OpenAI, serve `openai/text-embedding-3-large` e
**aceita o parâmetro `dimensions`**. Custo medido: US$ 0,00000078 por consulta.
Compatibilidade preservada — mesmo modelo, mesmas dimensões.

Aplicado: `supabase_vector_tool` e `vectorize_legal_docs.py` apontam para o
OpenRouter; `OPENAI_API_KEY` saiu de `api.py` (`/ready`), `.env-example`,
`docker-compose.yml` e do CI.

Dois defeitos apareceram no caminho:

1. **Guard testando a chave errada.** O código fazia
   `if os.getenv("OPENROUTER_API_KEY")` e em seguida `openai.OpenAI()` **sem
   argumentos** — que lê `OPENAI_API_KEY` e vai para api.openai.com. A
   ferramenta parecia configurada enquanto batia numa conta sem crédito.
2. **Fallback dimensionalmente impossível.** Não havendo embedding, caía para
   `all-MiniLM-L6-v2`, de **384 dimensões**, contra uma coluna de 1.536. Nunca
   poderia casar; só servia para transformar "embeddings fora do ar" em
   resultado silenciosamente inútil. Removido — e com ele a dependência
   `sentence-transformers`, a mais pesada da imagem (arrasta o torch).

### ⚠️ A causa raiz: a busca vetorial consulta a tabela errada

Com os embeddings funcionando, a busca **continuou devolvendo zero**. A
investigação chegou aqui:

| Tabela | Linhas | Dimensões | `embedding_model` | `source_file` |
|---|---:|---:|---|---|
| `legal_documents` | 893 | **3072** | `text-embedding-3-large` | `DIREITO ADMINISTRATIVO 2025-2021.md`, … |
| `documents` | 2166 | **1536** | ausente | ausente |

A RPC `match_legal_documents` **aceita** consulta de 1.536 e **recusa** uma de
3.072 (`different vector dimensions 1536 and 3072`). Ou seja: ela lê
`documents`, não `legal_documents`.

**O corpus jurídico — os 893 chunks gerados a partir dos 21 documentos do STF
em `docs/` — nunca foi consultado.** A busca sempre rodou contra outro acervo,
sem relação com este serviço.

Prova decisiva: um documento embutido com o **próprio conteúdo** não se
encontra, e a maior similaridade é **0,064** — vetor praticamente ortogonal,
contra o corte de 0,10 em `MIN_SIMILARITY_THRESHOLD`. Daí o zero.

Dois problemas menores, que só apareceriam depois deste:

- **`area_direito` não casa.** Gravado em maiúsculas e inconsistente
  (`DIREITO CONSTITUCIONAL STF` com sufixo, `DIREITO AGRÁRIO` e
  `DIREITO AGRÁRIO STF` coexistindo, e um `# 2022` vindo de parsing de
  markdown). O filtro compara por igualdade exata com `"Direito Civil"`.
- **Cobertura fina.** Numa amostra de 400 chunks: Administrativo (199),
  Constitucional (168), Ambiental (21), Civil (4), Agrário (2). Cinco das 20
  disciplinas de `MATERIAS`.

> **Consequência.** As questões de hoje repousam apenas em busca web (Serper) e
> conhecimento pré-treinado. Isso reforça a tese das fontes oficiais, mas
> **impede uma linha de base honesta**: medir agora mediria um sistema cujo RAG
> nunca funcionou, e a comparação "depois" ficaria lisonjeira pelo motivo
> errado. F0.5b e F0.8 ficam bloqueadas aguardando decisão.

### ✅ Resolvido — e a hipótese acima estava errada

**A RPC não lia a tabela errada.** O que havia era descasamento de **modelo de
embedding**, e a correção foi inteiramente em Python — nenhum SQL.

A tabela `documents` é o corpus do `oral_question_generation` (o `source` do
metadata aponta para o repositório dele), construída com
**text-embedding-3-small** em 1.536 dimensões nativas. Este serviço consultava
com **text-embedding-3-large truncado em 1.536**: mesma dimensionalidade,
espaço vetorial diferente. Medido embutindo um documento com o próprio
conteúdo e buscando por ele:

| Modelo de consulta | Auto-similaridade | Encontra a si mesmo? |
|---|---:|---|
| `text-embedding-3-small` | **1,0000** | sim |
| `text-embedding-3-large` (1536) | 0,0486 | não |

Como 0,0486 fica abaixo do corte de 0,10, **toda** busca devolvia zero.

Somava-se a isso o filtro por `area_direito`, chave da tabela
`legal_documents`, enquanto `documents` grava `disciplina`. E duas matérias
precisam de conversão de caixa: `MATERIAS` escreve "Direito do Trabalho", a
ingestão gravou "Direito Do Trabalho", e a RPC filtra por contenção JSONB, que
é sensível a caixa.

**Decisão do usuário:** a busca fica em `documents`, que está mais atualizada
e cobre **12 disciplinas** contra 5 de `legal_documents`.

| Disciplina | chunks | | Disciplina | chunks |
|---|---:|---|---|---:|
| Administrativo | 381 | | Empresarial | 121 |
| Constitucional | 337 | | Previdenciário | 119 |
| Processual Civil | 308 | | Ambiental | 106 |
| Tributário | 260 | | Financeiro | 43 |
| Civil | 235 | | do Trabalho | 31 |
| Penal | 216 | | Processual do Trabalho | 9 |

Ausentes de `documents`: Urbanístico, Difusos e Coletivos, Econômico, Agrário,
Internacional, Processual Penal, Seguridade Social e Eleitoral — oito das 20 de
`MATERIAS`. Para elas a busca volta vazia, que é fato apurado, não erro.

`embed_query` passou a **levantar** quando a dimensionalidade não bate com a
base, em vez de deixar passar vetor de tamanho errado e produzir similaridade
aleatória. Esse silêncio é como o defeito passou despercebido.

Verificado: 7 a 9 referências RAG por disciplina, onde antes eram 0.

**Nota F0.6.** `Dockerfile` virou multi-estágio: `base` (dependências de
produção e código), `testing` (acrescenta as de desenvolvimento, `tests/` e
`pytest.ini`, e roda lint e suíte num `RUN`) e `production` (imagem final, sem
ferramenta de teste). `requirements.txt` foi dividido — as dependências de
teste, que eu havia colocado nele na F0.1, pesavam a imagem de produção e
foram para `requirements-dev.txt`.

Como os testes rodam num `RUN`, **falha de teste falha o build**: não há como
publicar imagem cuja suíte não passa. Verificado introduzindo um teste que
falha de propósito — o build parou.

O workflow ganhou um job `quality` (lint + suíte, sem Docker, retorno em
segundos e cobrindo `scripts/`, que não entra na imagem), do qual o `deploy`
depende. E o passo de publicação passou a apontar `target: production`, sem o
que a imagem publicada carregaria `pytest`, `ruff` e a suíte inteira.

### ⚠️ O estágio pegou dois defeitos na primeira execução

**1. Importar o pacote exigia credencial.** `utils/llms.py` construía os dois
`ChatOpenAI` em tempo de import, passando `os.getenv("OPENROUTER_API_KEY")` —
que é `None` sem a variável. O cliente então procurava `OPENAI_API_KEY` e
levantava `OpenAIError: Missing credentials`. A suíte não rodava em nenhum
ambiente sem `.env`.

Efeito colateral de módulo que depende de segredo é armadilha: quebra longe de
onde foi causado e com mensagem que aponta para a chave errada. Corrigido com
um proxy preguiçoso que constrói no primeiro uso e, sem chave, falha com
mensagem que diz o que fazer. O pacote agora importa e o grafo compila sem
credencial alguma.

**2. Mais onze testes que passavam sem testar nada.** A conversão da segunda
leva tratou `return True` / `return False`, mas não `return all_found` — que é
a forma usada em `test_migration_structural.py` (6 testes) e
`test_api_endpoints.py` (5). Os da API foram convertidos em `assert`; o arquivo
estrutural foi para `tests/legacy/`.

O caso mais grave: `test_dockerfile_updated` exige `COPY src/ /app/`,
`RUN mkdir -p /app/debug_logs` e um `VOLUME` de caminho único — a infraestrutura
**anterior** à imagem atual, que roda como não-root, cria diretórios com
`install -d --owner app` e é multi-estágio. Um teste que exige a versão antiga
da infraestrutura é pior que nenhum: consertá-lo para passar reverteria as
melhorias.

Suíte honesta: **295 passando**, e os avisos do pytest caíram de 13 para 7.

### F0.5 — Chave assíncrona (isolada)

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| FA.1 | `arun_flow` / `ainvoke` + religação dos 3 caminhos | concluído | 2026-08-18 | — | `test_execucao_async.py` → **11 passed**; suíte → **141 passed** | geração real pelos 2 caminhos |
| FA.2 | `_global_tracker` → `ContextVar` | concluído | 2026-08-18 | — | 2 testes de concorrência | ver nota FA |

**Nota FA.** A conversão foi feita **com os 8 nós ainda síncronos**, de
propósito: assim, se algo quebrar, é a troca de `invoke` por `ainvoke`, e não
um nó novo. Nó síncrono continua funcionando sob `ainvoke` — o LangGraph o
envolve em `RunnableCallable` e o despacha ao executor, sem bloquear o loop.

A forma assíncrona virou a primitiva (`arun_flow`), e a síncrona uma fachada
com guarda: `asyncio.run()` dentro de um loop em execução levanta um
`RuntimeError` cuja mensagem não diz o que fazer, então a guarda o troca por
uma instrução ("use `await arun_flow(...)`"). Nenhum ponto de entrada precisou
mudar — `run.py`, `main.py` e os scripts seguem na fachada; `api.py` já
aguardava `run_flow_async`.

`flow_executor.run_flow_async` deixou de despachar para `ThreadPoolExecutor`.
Com o grafo em `ainvoke` a thread intermediária perdeu função, e com ela saiu o
`asyncio.get_event_loop()` dentro de corrotina, depreciado desde o Python 3.12.

**`_global_tracker` virou `ContextVar`.** O `ainvoke` torna a concorrência
real, e com um global de módulo duas gerações em voo gravariam o rastro uma da
outra no mesmo arquivo.

Um detalhe que o teste pegou e vale registrar: **`loop.run_in_executor(None, fn)`
cru NÃO propaga contexto.** Quem propaga é o helper do LangChain, que despacha
`partial(copy_context().run, fn)` — e é por ele que o LangGraph passa. O teste
foi reescrito para exercitar o caminho real, com um grafo de verdade, em vez da
API crua do asyncio, que daria falso negativo.

Duas asserções também precisaram sair de busca no texto para **AST**: elas
procuravam `invoke` e `run_in_executor` no fonte e batiam nos próprios
comentários que explicam por que esses nomes não são mais usados.

Verificação fim a fim nos dois caminhos: síncrono (`run_flow`) em 28,6 s, e
assíncrono pela API (`POST /gerar-questao`) devolvendo 2 perguntas, 7
referências RAG e 3.410 caracteres de padrão de resposta.

### F1 — Contratos de evidência (sem rede)

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F1.1 | `models/evidence.py` | concluído | 2026-08-17 | — | `test_evidence_contracts.py` → **22 passed** | 233 linhas, cópia literal |
| F1.2 | `models/generation_context.py` | concluído | 2026-08-17 | — | (testes na F4) | 127 linhas, cópia literal |
| F1.3 | `research/sources/base.py` + `tools/exceptions.py` | concluído | 2026-08-17 | — | (testes na F2b, com respx) | 222 + 57 linhas |
| F1.4 | `utils/document_classifier.py` (precedência doc 07 §4) | concluído | 2026-08-17 | — | (testes na F5) | 173 linhas, cópia literal |
| F1.5 | Volume `research-cache` no Docker | concluído | 2026-08-17 | — | `docker compose config` OK | Dockerfile + compose |

**Nota F1.** Cópia praticamente literal: os módulos não importam CrewAI e
dependem só de `pydantic`, `httpx` e stdlib. Único ajuste necessário foi o
prefixo dos imports relativos. `tools/exceptions.py` entrou junto porque
`base.py` depende dele — e são os erros tipados (`SourceUnavailableError`,
`SourceTimeoutError`, `SourceEmptyError`) que sustentam a degradação
explícita: "a fonte falhou" não pode se confundir com "a fonte respondeu e não
havia nada".

**Testes portados com poda.** `test_evidence_contracts.py` do repo oral tem 350
linhas, mas quatro das seis classes dependem de `quality_score` e
`reference_question` — o `publication_gate`, que por decisão não é portado.
Ficaram as duas que cobrem os contratos (18 testes).
`test_generation_context.py` foi descartado por inteiro: depende de
`context_preparer`, `context_store`, `evidence_builder` e `orchestrator`, todos
da F4. Volta lá.

**Quatro testes novos, específicos deste repositório.** O serviço oral não tem
este risco porque não usa LangGraph: aqui cada nó serializa o estado inteiro
com `model_dump()` e o LangGraph revalida com `FlowState(**d)` antes do nó
seguinte. Um contrato que não sobreviva a esse ciclo se degrada em silêncio ao
longo dos 8+ nós. Verificado sobre 10 ciclos:

- o `sha256` da âncora é estável (se mudasse, o verificador atestaria conteúdo
  que não corresponde ao texto);
- `policy` **não se refaz** a cada nó, apesar de ter `default_factory` que lê o
  ambiente — uma virada de `EVIDENCE_POLICY` no meio da execução não faz o nó 7
  rejeitar o bundle que o nó 4 aceitou;
- o bundle inteiro (âncora, palavras, hashes) sobrevive;
- `retrieved_at` continua `datetime`, não vira string.

**Volume `research-cache`** montado em `/app/.cache/research`, criado no
Dockerfile com o mesmo `install -d --owner app --mode 0750` das outras três
pastas — o container roda como uid 10001, e um mount novo sem esse tratamento
não seria gravável. As variáveis das fases seguintes já entraram no compose com
default, para a virada não exigir edição de deploy.

### F2a — Extração de citação de norma (sem rede, sem cota)

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F2a.1 | `extrair_citacoes_de_norma` | concluído | 2026-08-17 | — | `test_verificar_legislacao.py` → **23 passed** | renomeado, ver desvio 4 |
| F2a.2 | Nó `verificar_legislacao_citada` em modo observação | concluído | 2026-08-17 | — | idem; suíte → **130 passed** | entre `gerar_resposta` e `gerar_quesitos` |
| F2a.3 | Interruptor `USE_EVIDENCE_PIPELINE` | concluído | 2026-08-17 | — | 6 testes de rollback | passthrough com `false` |

### F2b — Senado + Planalto

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F2b.1 | `SenadoLegisClient` (vigência por dispositivo) | concluído | 2026-08-18 | — | `test_legislacao_composicao.py` → **10 passed** | verificado contra a API real |
| F2b.2 | `PlanaltoClient` (texto consolidado) | concluído | 2026-08-18 | — | idem | 3/3 artigos recortados |
| F2b.3 | Composição + nó `async` + `research/legislacao.py` | concluído | 2026-08-18 | — | `test_verificar_legislacao.py` → **25 passed**; suíte → **153 passed** | ver nota F2b |
| F2b.4 | Bloco `evidencias_auditoria` na saída | concluído | 2026-08-18 | — | idem | antecipado da F7, sem ele a métrica não existe |
| F2b.5 | **Medição intermediária** | concluído | 2026-08-18 | — | 10/10 | [`baseline/pos-f2b.json`](baseline/pos-f2b.json) |

**Nota F2b.** O composto Senado + Planalto vive no repo oral dentro de
`tools/legal_sources_tools.py`, que é acoplado ao CrewAI. Portei o **conteúdo**
para `research/legislacao.py`, como utilitário chamado pelo nó — conforme o
doc 03 §1.

Uma divergência deliberada da origem: os clientes são **injetados** em vez de
criados a cada chamada. Uma geração cita várias normas, e abrir um par de
conexões por citação desperdiça handshake e impede o circuit breaker de
acumular histórico entre elas.

**Verificado contra as APIs reais**, não só com mock:

| Consulta | Situação apurada | Revogado | Texto |
|---|---|---|---|
| Lei 8.112/1990, art. 8 | `VIGENTE (partes revogadas: caput, Inciso 3, caput, Inciso 4)` | **False** | ✅ |
| Lei 8.112/1990, art. 37 | `VIGENTE (com alterações de redação)` | False | ✅ |
| Constituição Federal, art. 37 | `VIGENTE (com alterações de redação)` | False | ✅ |

A primeira linha é o caso que o doc 01 §2 usa como exemplo: **revogação de
inciso não revoga o caput**. Confirmado em dado real — tratar os dois como um
só faria o gate reprovar toda questão que cite o artigo.

### ⚠️ Dois defeitos de teste encontrados no caminho

**1. O cache de fontes vazava entre testes.** Os clientes gravam cada resposta
em disco (`RESEARCH_CACHE_DIR`). O cache é obrigatório em produção — o plano
gratuito da jurisprudencias.ai dá 5 buscas por dia —, mas em teste um mock
gravado passa a ser servido a todos os testes seguintes **sem tocar a rede**, e
sobrevive à sessão contaminando execuções reais.

Aconteceu comigo: um primeiro mock com a forma errada do payload
(`DetalheNorma` em vez de `DetalheDocumento`) foi gravado, e os testes
seguintes passaram a falhar sem que o mock certo fosse sequer consultado.
Corrigido com fixture `autouse` que aponta o cache para `tmp_path` — `autouse`
de propósito, porque depender de lembrar de pedi-la reproduz o problema no
primeiro esquecimento.

**2. Um teste passava pelo motivo errado.** `test_situacao_nasce_nao_apurada`
foi escrito na F2a, quando o nó só observava, e continuou passando na F2b
apenas porque o mock não trazia dispositivos. Reescrito: agora afirma que a
vigência **é** apurada quando a fonte responde, e que continua `None` quando
ela falha — que é a distinção que o campo existe para preservar.

O backoff entre tentativas (0,5 s → 1 s → 2 s) também foi anulado nos testes:
é o comportamento certo contra API instável e **não muda em produção**, mas
custava 3,5 s por fonte nos cenários que simulam 503. A suíte caiu de 7,85 s
para 0,24 s.

**Antecipação da F7.** O bloco `evidencias_auditoria` em `QuestaoJuridica`
entrou aqui, e não na fase própria, porque sem ele o dado fica no `FlowState` e
nunca chega à saída — ou seja, a métrica "dispositivos revogados citados" não
existiria. Campo **separado** de `referencias_rag`: aquele modelo valida
`score_similaridade` em [0, 1], e fonte oficial não produz score, então
sobrecarregá-lo levantaria no último nó, depois de toda chamada de LLM paga.

### 🔎 O que a primeira medição com fontes reais revelou

A medição pós-F2b encontrou **duas normas apontadas como inexistentes** na base
oficial do Senado. Investigadas uma a uma, eram coisas opostas:

**`Lei 4.500/2022` — invenção real.** Não existe lei federal com esse número e
ano; a Lei 4.500 é de **1964**. O modelo fabricou a citação, e a consulta ao
Senado a pegou logo na primeira medição. É exatamente o defeito que este
projeto existe para eliminar, agora mensurável.

**`Decreto 20.910/32` — falso positivo, e do tipo mais caro.** O decreto é real
e clássico (prescrição quinquenal contra a Fazenda Pública, de 1932). A causa
estava no heurístico de ano de dois dígitos herdado do repo oral: o corte em 40
mandava `/32` para **2032**. A norma "de 2032" não existe, então a verificação a
classificava como inexistente — e a mensagem gerada instrui o modelo a **não
citar a norma**. Suprimir fundamento legítimo é pior que não verificar, porque
é o que ensina a equipe a desligar a verificação.

Corrigido sem arbitrar século, usando o único fato disponível: **norma não vem
do futuro**. Se o corte produz ano posterior ao corrente, a citação é do século
XX. Verificado contra a base real:

```
Decreto 20.910/32   encontrada=True   -> Decreto nº 20.910 de 06/01/1932
Lei 4.500/2022      encontrada=False  -> (não existe)
```

Teste de regressão cobre `Decreto 20.910/32`, a LINDB (`/42`) e o CTN (`/66`),
mais uma varredura que afirma que **nenhuma** citação de dois dígitos resolve
para o futuro.

> **Consequência de método.** A métrica separou três estados que estavam
> colapsados em "não apurado": `norma_encontrada=True` (existe),
> `False` (a fonte respondeu e não existe — indício de invenção) e `None` (a
> fonte não respondeu — não sabemos). Sem essa distinção, o relatório acusaria
> invenção sempre que o Senado estivesse instável, e o primeiro falso positivo
> desmoralizaria a métrica.

### F3 — Jurisprudência: STJ Dados Abertos + jurisprudencias.ai

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F3.1 | `STJOpenDataClient` (`official_primary`) | concluído | 2026-08-18 | — | `test_stj_open_data.py` → **7 passed**; suíte → **181 passed** | medido no acervo real |
| F3.2 | `JurisprudenciasAIClient` (STF + busca livre) | concluído | 2026-08-18 | — | consulta real: 2 acórdãos do STJ | ver nota F3 |
| F3.3 | `judgment_coherence` + `source_verifier` | concluído | 2026-08-18 | — | `test_judgment_coherence.py` → **14 passed** | 5 casos do doc 07 §5 |
| F3.4 | `TERMOS_POR_MATERIA` + 4 vocabulários novos | concluído | 2026-08-18 | — | idem; suíte → **174 passed** | 20/20 matérias cobertas |

**Nota F3.** Os quatro módulos vieram quase literais; o único ajuste foi
`config.constants` → `utils.constants`, onde vive o `TERMOS_POR_MATERIA` deste
repositório.

**jurisprudencias.ai**, contra a API real: dois acórdãos do STJ voltaram como
`secondary` + `retrieved` + `content_scope=summary_or_excerpt`, exatamente o
contrato — trechos de 45 e 75 palavras **nunca** podem ser promovidos a
`content_verified`, por mais longos que sejam. É o que preserva a disputa por
âncora a favor do STJ. Essa consulta gastou 1 das 5 buscas diárias.

**STJ Dados Abertos**, medido no acervo real (Primeira Seção, junho/2026):

| Medida | Valor |
|---|---|
| Acórdãos por dump mensal | 84 |
| Palavras por acórdão (mediana) | **348** |
| Acórdãos sem texto aproveitável | **0 de 84** |
| Tamanho do dump | 230–530 KB |
| Listagem CKAN | 2,3 s |

A mediana de 348 palavras confirma o número do doc 01 §4 (~314) e é **4× o
chunk do corpus próprio** (~85). É material de âncora de verdade.

### ⚠️ Defeito encontrado: a busca do STJ ignorava acento

A filtragem local fazia apenas `lower()`. O acervo é redigido em caixa alta
**acentuada** ("PRESCRIÇÃO", "CONTRATO BANCÁRIO"), e uma consulta escrita sem
acento — como o modelo frequentemente a formula — não casava nada. Medido em
seis meses de acervo:

| Consulta | Antes | Depois |
|---|---|---|
| `improbidade administrativa dolo` | 5/6 meses | 5/6 |
| `dano moral responsabilidade civil` | 5/6 | 5/6 |
| **`prescricao tributaria credito`** | **0/6** | **4/6** |
| `contrato bancario juros` | 1/6 | 1/6 |

O cliente da jurisprudencias.ai já normalizava assim; este não. Corrigido dos
dois lados da comparação.

> **Nuance da fonte, que importa para a F4.** O STJ não expõe índice de busca:
> são dumps mensais por órgão julgador, com ~84 acórdãos cada. Achar um tema
> exige varrer vários meses — barato depois do cache (0,1 s), caro na primeira
> vez (~3 s por mês). O orquestrador precisa decidir quantos meses varrer, e a
> jurisprudencias.ai continua sendo a fonte de **cobertura e atualidade**,
> enquanto o STJ é a de **volume de texto oficial**.

**Vocabulário completo.** `TERMOS_POR_MATERIA` cobre agora as 20 matérias de
`MATERIAS`, sem órfãos. As 16 do oral casam exatamente; as 4 novas são
Processual Penal, Eleitoral, Seguridade Social e Internacional — as duas
primeiras por serem peça-pesadas.

**Aderência sem confiar em tag.** Os testes de coerência subiram de 3 para 14 e
incluem os cinco casos mínimos do doc 07 §5, entre eles a regressão
obrigatória: marcar um julgado penal como "Direito Constitucional" e confirmar
que o **conteúdo** o rejeita. Um dos testes afirma que o veredicto é idêntico
para o mesmo texto com tags opostas — se algum dia divergir, alguma tag entrou
no cálculo.

### F4 — Orquestrador, bundle e contexto congelado

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F4.1 | `ResearchOrchestrator` + `research_logger` + degradação | concluído | 2026-08-18 | — | suíte → **211 passed** | ver nota F4 |
| F4.2 | `evidence_builder` + lastro por modalidade (400/600/800) | concluído | 2026-08-18 | — | `test_preparar_contexto.py` → **30 passed** | `bundle_tem_lastro_suficiente(*, minimo)` |
| F4.3 | Nó `preparar_contexto_geracao` + congelamento | concluído | 2026-08-18 | — | idem | bundle fora do estado |
| F4.4 | Consulta por `tipo_questao`/`tipo_peca` | concluído | 2026-08-18 | — | idem, 6 subtipos | `TERMOS_POR_PECA` |
| F4.5 | `context_ready` vira gate | **decidido — não vira** | 2026-08-19 | — | n/a | 27 execuções da janela madura, ver nota F4.5 |
| F4.6 | **Medição intermediária** | concluído | 2026-08-18 | — | 10/10 | [`baseline/pos-f4.json`](baseline/pos-f4.json) — deu o `0/7` |

**Nota F4.** Portados `orchestrator.py`, `evidence_builder.py`, `datajud.py` e
`research_logger.py` (este trocando `logging` da stdlib por `loguru`), mais um
`research/formatters.py` novo — extraído do `legal_sources_tools.py` do oral,
que é acoplado ao CrewAI.

**Duas adaptações que só as subjetivas exigem:**

*Lastro por modalidade.* O oral usava `MINIMO_PALAVRAS_CONTEUDO` (100) também
para o bundle. Aqui não serve: 500 palavras sustentam uma dissertativa e não
sustentam uma peça. A assinatura virou
`bundle_tem_lastro_suficiente(bundle, *, minimo)`, com 400/600/800 por
modalidade. **A constante NÃO foi tocada** — ela governa outra decisão, se um
*item* tem texto bastante para valer como fundamento (`content_verified`).
Subi-la rebaixaria todo item legítimo e contradiria a escada do doc 07 §6. Há
teste travando as duas separadas.

*Consulta por subtipo de peça.* O que ancora uma peça é o cabimento e o rito,
não o mérito — buscar pelo mérito traz acórdão que não sustenta a peça pedida.
Os 6 subtipos têm vocabulário processual próprio, e um teste afirma que
`TERMOS_POR_PECA` cobre exatamente o enum `TipoPeca`.

**Verificação em execução real**, duas modalidades:

| Caso | Âncora | Autoridade | Palavras | Lastro (mínimo) |
|---|---|---|---|---|
| `padrao` · Administrativo | jurisprudencias.ai | `secondary` / `identity_verified` | 114 | **False** (400) |
| `peca/agravo` · Proc. Civil | **STJ** | `official_primary` / `content_verified` | 2.584 | True (800) |

As três coisas que se queria provar aconteceram: o **STJ venceu a disputa por
âncora** contra o recorte da jurisprudencias.ai; a consulta da peça incorporou
"agravo de instrumento cabimento rol taxativo"; e o piso discriminou por
modalidade — o mesmo bundle de 114 palavras seria "suficiente" pelo critério
antigo de 100.

**Decisão de arquitetura: o bundle não viaja no estado.** Cada nó serializa o
estado inteiro com `model_dump()`, e o `track_state` grava snapshot em disco a
cada nó. Um bundle completo tem 50–250 KB de inteiro teor — seriam dez
serializações, dez revalidações e dez gravações num volume de **logs**. O
doc 07 §1 já prescrevia a saída ("a geração recebe apenas `context_id`"): o
bundle é persistido uma vez em `RESEARCH_CACHE_DIR/contextos/`, e o estado leva
só `material_ancora` renderizada e um `resumo_evidencia` com a identificação
verificável. Um teste afirma que `FlowState` **não tem** campo de bundle.

**`context_ready` nasce em observação.** É calculado e registrado, mas não
bloqueia. Primeiro se mede a taxa real sobre execuções reais; ligar o gate no
primeiro dia, sem série histórica, reprova em massa por erro de apuração — e
ensina a equipe a desligá-lo.

### Nota F4.5 — a série histórica chegou, e ele **não** vira gate

O item pedia para decidir sobre dado, não implementar às cegas. O dado veio de
104 execuções gravadas em `outputs/`, das quais só as de 18/08 têm o pipeline
completo. Isolando a **janela madura** (16h–17h, depois de a F6 fechar):

| | execuções | |
|---|---:|---|
| `context_ready = True` | **11** | 41% |
| sem bundle nenhum | 12 | 44% |
| bundle presente, `sufficient_evidence` reprova | 4 | 15% |
| **total** | **27** | |

**Ligar o gate reprovaria 59% das gerações** — e a causa dominante não é
qualidade da questão, é ausência de material: 12 das 16 reprovações são
"nenhum item com texto para servir de âncora". O critério que de fato mede
suficiência do lastro reprova 4 em 27.

> **Decisão: `context_ready` permanece em observação, indefinidamente.**
>
> É a mesma conclusão da F9.2, pelo mesmo motivo de fundo: o gargalo medido é
> **cobertura de fonte**, e nenhum gate resolve indisponibilidade. Um gate que
> reprova 3 de 5 gerações por a fonte não ter respondido é exatamente o gate
> que a equipe desliga na primeira semana — e aí ele deixa de pegar o caso
> real. A lição 2 do checklist ("gate novo nasce em modo observação") tem um
> corolário que este dado torna explícito: **gate que nasce em observação só
> sai dela quando a série mostra que ele reprovaria o defeito, e não a
> circunstância.**
>
> Revisitar quando a disponibilidade de âncora passar de ~80%. Hoje está em
> 41%–56% conforme a janela.

> ### ⚠️ A F4 sozinha ainda não entrega valor
>
> A âncora está recuperada, escolhida por autoridade, congelada e auditada — e
> **ainda não chega ao prompt**. Este é exatamente o estado em que o serviço
> oral ficou por semanas, com `fontes_jurisprudenciais_usadas` voltando vazio
> em execuções auditadas.
>
> Guardar a evidência no estado não é integrá-la. Quem fecha essa lacuna é a
> **F6**, e é por isso que a medição intermediária da F4.6 não faz sentido
> antes dela: não há o que medir na linha que decide o projeto.

### F5 — Correções dos validadores

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F5.1 | `citation_validator` + `inaceitabilidade` | concluído | 2026-08-18 | — | `test_citation_validator.py` (3) | renomeado, ver desvio 4 |
| F5.2 | Normalização de variantes + extração abreviada | concluído | 2026-08-18 | — | `test_validadores_por_modalidade.py` → **31 passed** | defeito novo, ver nota F5 |
| F5.3 | `titulo_caso`/`referencia_caso` no `ReferenciaRAG` | concluído | 2026-08-18 | — | verificado no corpus real | precedência doc 07 §4 |
| F5.4 | `document_scope_validator` | concluído | 2026-08-18 | — | `test_document_scope_validator.py` (4); suíte → **235 passed** | — |
| F5.5 | **Quatro adaptações por modalidade** | concluído | 2026-08-18 | — | idem | ver nota F5 |

**Nota F5.** Portados `citation_validator`, `document_scope_validator` e
`inaceitabilidade`. Segunda colisão de nome resolvida: `extrair_citacoes` do
`citation_validator` virou `extrair_citacoes_do_texto` (reconhece toda citação
— súmula, tema, informativo, acórdão, artigo), distinta de
`extrair_citacoes_de_norma` do Senado (só normas). Não são intercambiáveis.

### Quatro adaptações por modalidade

Sem elas, os validadores do oral **reprovariam toda peça e todo parecer** — e
reprovação errada é o que ensina a equipe a desligar o gate, momento em que ele
deixa de pegar o caso real.

1. **Severidade.** Em `parecer` e `peca` a "pergunta" é um **comando** único
   ("interponha o recurso cabível", "opine sobre"), redigido no vocabulário
   processual da peça pedida. Bloquear ali reprova a peça por ser uma peça.
   Nessas modalidades a extrapolação vira aviso, para ser medida antes de
   barrar. Em `padrao` continua bloqueante — lá o defeito visado é real:
   cobrança ampla com fonte estreita. O `texto_apoio` **nunca** bloqueia:
   inventar o caso é a tarefa.
2. **Rótulos irrelevantes em peça.** O padrão de resposta de uma peça *é* feito
   de artigo e precedente — endereçamento, cabimento, tempestividade,
   prequestionamento. "dispositivo normativo externo" e "precedente ou tribunal
   específico" saem do cálculo só nessa modalidade. A lista tem exatamente dois
   rótulos, e há teste travando o tamanho: ampliá-la desligaria o validador
   para a modalidade inteira.
3. **Separador de milhar.** `_is_supported` compara por substring literal, e o
   acervo escreve tanto `art. 1.009` quanto `art. 1009`. Sem normalizar, uma
   peça que cita corretamente o artigo do CPC é reprovada porque o acórdão o
   grafa sem o ponto. A normalização preserva `1.9`, que não é milhar.
4. **Quesito plano e estrutural.** `_iter_quesito_sections` lia só a forma do
   oral (`quesito_variavel` + `criterios` aninhados); aqui `QuesitoPergunta` é
   plano. Sem aceitar as duas, o validador varreria **zero** quesitos e passaria
   em silêncio — pior que reprovar. E as rubricas de **forma** de `parecer` e
   `peca` (endereçamento, ementa, relatório, fechamento) são puladas:
   "endereçamento" não é regime jurídico que precise de lastro em acórdão.

### ⚠️ Defeito novo: a citação abreviada nunca era conferida

A normalização já tratava `Info 1155` ≡ `Informativo nº 1155` — é a correção #1
do doc 04 §1. Mas o **extrator** exigia a palavra por extenso, então
`Info 1155` não era sequer reconhecido como citação e nunca chegava a ser
verificado. Falso **negativo** no antialucinação, e inconsistente com o próprio
dicionário de sinônimos do módulo. Corrigido: as duas formas extraem e
normalizam idêntico.

### Adaptação do modelo de referências (doc 07 §3 previa)

Os validadores acessam `ref.titulo_caso` e `ref.referencia_caso`, que **não
existiam** no `ReferenciaRAG` deste repositório — levantariam `AttributeError`
no último nó, depois de toda chamada de LLM já paga.

O corpus tem os dados: `metadata.referencia` traz a identidade granular
("Constituição Federal de 1988 (Direito de Reunião)") e `document_name`, o
contêiner ("Relatório de Extração Direito Constitucional (Infos 1003-1007)").
É exatamente a precedência do doc 07 §4 — *um nome amplo de relatório é
contêiner, não identidade do chunk*.

Sem `titulo_caso`, dois chunks do mesmo relatório pareceriam o mesmo
documento-âncora e a checagem de **mistura de julgados** nunca dispararia.
Verificado no corpus real: `titulo_caso='Aviso Prévio em Manifestações'` contra
`documento_nome='📂 Relatório de Extração Direito Constitucional (In 2…'`.

### F6 — Injeção da âncora como tema (entrega única)

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F6.1 | `question_config/blocos_evidencia.py` | concluído | 2026-08-18 | — | `test_injecao_ancora.py` → **69 passed** | por etapa E modalidade |
| F6.2 | Variável `bloco_evidencia` nos 24 templates vivos | concluído | 2026-08-18 | — | 24/24 formatam; suíte → **304 passed** | declaração + corpo juntos |
| F6.3 | Bloco anti-spoiler por modalidade | concluído | 2026-08-18 | — | idem | **0 vazamentos em 6** |
| F6.4 | Reescrita do guardrail de `gerar_resposta` | concluído | 2026-08-18 | — | idem | não manda mais ignorar a base |
| F6.5 | **Medição: âncora aparece no `texto_apoio`** | concluído | 2026-08-18 | — | `baseline/pos-f6.json` | **0/7 → 3/6** |

### F7 — Log de pesquisa e auditoria

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F7.1 | `research_logger` (árvore, uma linha por fonte) | concluído | 2026-08-18 | — | árvore verificada em execução real | antecipado na F4, para o orquestrador |
| F7.2 | Bloco `evidencias_auditoria` no JSON final | concluído | 2026-08-18 | — | verificado ponta a ponta | antecipado na F2b; ampliado na revisão da F4 |

**Nota F7.** Ambos os itens foram **antecipados** por necessidade, e não por
planejamento: o `research_logger` entrou na F4 porque o orquestrador o importa,
e o bloco `evidencias_auditoria` entrou na F2b porque sem ele o dado ficava no
`FlowState` e a métrica de dispositivos revogados não existiria.

Árvore verificada em execução real:

```
🔎 PESQUISA · Direito Civil · 'Direito Civil indenização abandono afetivo presc'
 ├─ corpus vetorial         ✓  9 trechos          0ms  (cache)
 ├─ STJ Dados Abertos       ✓  3 acórdãos        3.4s  (rede)
 ├─ Senado Legis            ∅  0 itens            0ms  (rede)  sem resultados
 └─ DataJud                 ⊘  sem chave, pulado
```

Os quatro estados aparecem distintos — `✓ ok`, `∅ vazio`, `✗ falha`,
`⊘ pulado` —, com latência e origem (rede ou cache). É o que faltava para
distinguir "a fonte respondeu 4 normas em 400 ms" de "a fonte nem foi
chamada", que era o defeito que tornava a pesquisa invisível.

### F8 — Gates em modo observação

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F8.3 | `lastro_ausente` em vez de retorno verde silencioso | concluído | 2026-08-18 | — | `test_document_scope_validator.py` → **10 passed** (antes 4) | 6 testes novos, ver nota F8.3 |
| F8.1 | Gate de norma revogada | concluído | 2026-08-18 | — | `test_gates_observacao.py` → **35 passed** | 3 estados distintos, ver nota F8 |
| F8.2 | Gate de lastro + os dois validadores ligados ao fluxo | concluído | 2026-08-18 | — | idem; suíte → **336 passed** (na imagem) | 3 gerações reais, ver nota F8 |
| F8.4 | Nó `avaliar_gates` no grafo | concluído | 2026-08-18 | — | 5 testes de plumbing + 3 de contrato com o harness | entre `gerar_quesitos` e `formatar_questao` |

**Nota F8.3.** `document_scope_validator.py` devolvia `is_valid=True` com zero
issues quando o texto de suporte estava vazio — indistinguível de "varreu tudo
e está limpo". Agora emite uma issue `lastro_ausente` explícita.

Severidade **warning**, e não bloqueante, de propósito: fonte indisponível é
fato de disponibilidade, não defeito da questão. Bloquear ali reprovaria toda
geração feita com as fontes fora do ar. Há teste afirmando *warning*, e outro
afirmando que a issue **não** aparece quando só a legislação conferida
respondeu — o lastro é a união das fontes, e declarar ausência ali seria
mentira.

### ⚠️ O que a F8 encontrou: os validadores da F5 nunca eram chamados

`validar_citacoes` e `validar_escopo_documental` foram portados, adaptados por
modalidade e cobertos por teste na F5 — e **não havia um único call site em
`src/`** fora das próprias definições.

Do outro lado, `harness_baseline.py` já sabia ler
`evidencias_auditoria.citacoes.sem_lastro` e
`evidencias_auditoria.escopo_documental.issues[].severidade` desde a F0.5.
Nada escrevia essas duas chaves. Por isso as linhas "Citações sem lastro" e
"Issues bloqueantes de escopo" seguiam *não medido*: não faltava métrica,
faltava a chamada.

É a lição 0 do checklist na outra direção — *guardar a evidência no estado não
é integrá-la* virou *portar o validador não é ligá-lo*. A F8 é para a F5 o que
a F6 foi para a F4.

**Nota F8 — o nó, os gates e três descobertas.**

`flow/etapas/avaliar_gates.py` roda entre `gerar_quesitos` (o validador de
escopo varre os quesitos) e `formatar_questao` (que projeta o bloco na saída, e
segue puramente formatador). `validation/gates.py` tem os quatro gates como
**funções puras** `(dado apurado) -> GateResult`, testáveis sem montar grafo.

`GateResult` separa `aprovado` de `apurado`, e é essa separação que implementa a
decisão 2 do doc 04 §2:

| aprovado | apurado | significado |
|---|---|---|
| True | True | apurou e está limpo |
| True | **False** | **não havia o que apurar** — não é aprovação por mérito |
| False | True | apurou e encontrou o defeito |

`MODO_OBSERVACAO` é constante de módulo, **não variável de ambiente**: virar o
bloqueio é decisão de política tomada sobre a série histórica, e deve ser um
commit revisável, não um valor que alguém liga em produção sem ninguém ver. Há
teste montando os quatro cenários de reprovação e afirmando que nenhum devolve
`bloqueante=True`.

O gate de revogada distingue três ausências que "aprovado" sozinho colapsaria:
nenhuma norma citada, normas citadas sem vigência apurada (fonte fora do ar ou
citação sem dispositivo) e normas apuradas e vigentes. Só a terceira é
aprovação por mérito. E só a revogação **total** conta — há teste com o art. 8º
da Lei 8.112/1990, o caso do doc 01 §2.

### 🔎 Descoberta 1: o bundle não era relido, e a citação da âncora virava invenção

A primeira verificação real deu `sem_lastro: 1` numa peça — `art. 183` do CPC,
marcado como invenção. Investigado: `.env` traz
`RESEARCH_CACHE_DIR=/app/.cache/research`, o caminho **do container**. Numa
execução local `_persistir_bundle` falha com `OSError`, devolve `None`, e o nó
não tem de onde reler os julgados.

A citação do próprio acórdão que ancorou a questão passava então a ser contada
como invenção — o falso positivo mais caro que este gate pode produzir, e
exatamente o defeito do `Decreto 20.910/32` na F2b.

A correção não foi mexer no cache. O lastro passou a ser a **união de duas
vias**: o bundle relido do disco, quando disponível, e a **âncora renderizada**,
que já vive no estado (`material_ancora`) e é, por definição, o texto que os
quatro prompts receberam. A segunda não depende de disco nenhum.

Uma trava junto: `SEM_ANCORA_OFICIAL` — a instrução que substitui a âncora
quando nada foi recuperado — é explicitamente rejeitada como lastro. Sem isso o
gate lastrearia citações no próprio aviso de que não há lastro.

O bloco de auditoria passou a registrar `vias_de_lastro` com as duas
disponibilidades. `sem_lastro` sem esse denominador é um número que superestima
a invenção justamente quando uma via falhou — e quem lê o painel não teria como
saber.

> **Pendência de configuração, não de código.** `RESEARCH_CACHE_DIR` no `.env`
> local aponta para o caminho do container, então nenhuma execução local
> persiste bundle. Em produção o caminho é gravável e a via do disco funciona.
> Hoje isso aparece no JSON (`vias_de_lastro.bundle_relido_do_disco: false`) em
> vez de passar despercebido.

### 🔎 Descoberta 2: o estágio `testing` não continha o harness

`docker build --target testing` reprovou os três testes de contrato com
`FileNotFoundError: /app/scripts/harness_baseline.py`. O `scripts/` não era
copiado para a imagem — por decisão da F0.6, já que ele não vai para produção.

Desligar os três testes seria tirar do gate do build exatamente a verificação
de que a métrica não voltou a "não medido". `scripts/` passou a ser copiado no
estágio `testing` (só nele; `production` segue sem), e o `ruff` de dentro da
imagem agora cobre os três diretórios.

### 🔎 Descoberta 3: as chaves do harness são contrato

`ScopeIssue.as_dict()` emite `severity`, em inglês.
`harness_baseline._issues_bloqueantes_escopo` conta
`i.get("severidade") == "bloqueante"`. Projetar o dict cru na saída devolveria
**zero** — *medido e deu zero* — para uma questão com issue bloqueante. Pior
que não medir, e sem erro visível em lugar nenhum.

O nó traduz as chaves explicitamente, e três testes carregam o
`harness_baseline.py` de verdade e afirmam que ele lê o que o bloco emite.
Um deles trava o estado anterior: sem o nó, as duas linhas voltam a `None`.

**Verificado em 3 gerações reais**, uma por caminho:

| Execução | `insufficient_evidence` | `unsupported_legal_citation` | Escopo |
|---|---|---|---|
| Administrativo · `padrao` (sem âncora) | **∅ não apurado** | ✓ 2/2 lastreadas | ✓ 0 issues |
| Proc. Civil · `peca/agravo` (antes da correção) | ✓ 1.803 palavras | **✗ 1 de 6 sem lastro** | ✓ 2 avisos |
| Proc. Civil · `peca/agravo` (depois) | ✓ 2.584 palavras | ✓ **7/7 lastreadas** | ✓ 0 issues |

A primeira linha é o comportamento que a fase existia para garantir: sem bundle
congelado, o gate diz **não apurado** em vez de verde. A terceira mostra a
âncora creditada como fonte (`fontes_jurisprudenciais_usadas: ["CARTA ROGATÓRIA
22380"]`), lista que vinha vazia antes da correção.

> **A decisão de política que os dados sustentam.** Zero dispositivos revogados
> em três lotes de dez, e agora zero issues bloqueantes de escopo nas três
> execuções desta verificação. Não há sinal que justifique bloquear. Os gates
> nascem e **permanecem** em observação; a decisão volta à mesa na F9, com a
> série do painel.

### F9 — Medição final e decisão de política

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F9.1 | Medição final e tabela antes/depois | **concluído** | 2026-08-20 | — | **10/10** | [`baseline/final.json`](baseline/final.json) |
| F9.2 | Decisão sobre `EVIDENCE_POLICY` | **concluído — não migrar** | 2026-08-18 | — | n/a | 7 outputs do lote, ver nota F9.2 |
| F9.3 | Comparação entre modelos (2 eixos) | **concluído** | 2026-08-20 | — | 12/12 execuções | [`baseline/modelos/`](baseline/modelos/), ver nota F9.3 |
| F9.4 | Ajuste da régua de adesão + `max_tokens` | **concluído** | 2026-08-20 | — | suíte → **347 passed** | ver nota F9.1 |

**Nota F9.2 — a política fica em `corpus_anchored`, e a razão surpreende.**

Extraído dos sete outputs do lote final, que registram autoridade e verificação
da âncora:

| Disciplina · modalidade | Âncora | Autoridade | Verificação | Palavras |
|---|---|---|---|---:|
| Constitucional · `padrao` | ✅ | `official_primary` | `content_verified` | 2.584 |
| Civil · `padrao` | ✅ | `official_primary` | `content_verified` | 753 |
| Tributário · `parecer` | ✅ | `official_primary` | `content_verified` | 493 |
| Administrativo · `parecer` | ❌ | — | — | — |
| Proc. Civil · `peca/peticao_inicial` | ❌ | — | — | — |
| Civil · `peca/contestacao` | ❌ | — | — | — |
| Administrativo · `peca/apelacao` | ❌ | — | — | — |

Duas leituras, e a segunda inverte a pergunta:

1. **Disponibilidade de âncora: 3 de 7 (43%)**, abaixo dos 60% da rodada
   anterior e muito abaixo da barra de ~80%. As quatro ausências dão todas o
   mesmo motivo — *"nenhum item com texto para servir de âncora"*.

2. **Das âncoras produzidas, 3 de 3 já satisfazem `strict`.** Todas são
   `official_primary` + `content_verified`. Ou seja: neste lote, migrar para
   `strict` **não teria rejeitado nada** — seria um no-op.

O gargalo não é a qualidade da âncora, é a **existência** dela. Ligar `strict`
hoje não melhora nenhuma métrica medida e acrescenta um modo de falha: a
validação do `EvidenceBundle` levanta quando a âncora não é fonte primária
verificada (`evidence.py:196`), e a geração cai para `SEM_ANCORA_OFICIAL`.

Que esse modo de falha é real está registrado: a verificação da F4 mediu uma
âncora `secondary` / `identity_verified` de **114 palavras**, vinda da
jurisprudencias.ai. `strict` teria transformado aquela execução em execução sem
âncora nenhuma.

> **Decisão: `EVIDENCE_POLICY` permanece `corpus_anchored`.** Não porque a
> barra de 80% não foi atingida — embora não tenha sido —, mas porque a medição
> mostra que `strict` não tem o que rejeitar. Apertar um critério que hoje não
> morde, num lote em que o problema medido é a **ausência** de material, troca
> benefício zero por risco real.
>
> **O trabalho que os dados apontam** não é endurecer a política: é atacar as
> 4 execuções em 7 sem nenhum item com texto. É cobertura de fonte, e vale mais
> que qualquer ajuste de política.

**O ajuste pendente da métrica de adesão não pôde ser avaliado.** O limiar de
33% de sobreposição é calibrado para `padrao` e mede a coisa errada em peça —
mas **nenhuma das três peças bem-sucedidas do lote final produziu âncora**, e
sem âncora a métrica devolve `None`. A correção continua pendente, agora também
sem dado novo para orientá-la.

### Nota F9.3 — comparação entre modelos

Doze gerações, quatro configurações idênticas em três candidatos, um processo
por modelo (`scripts/comparar_modelos.py`). Custo real: **US$ 1,00**, contra
US$ 1,50 projetados no doc 06 §7.

| | gemini-3-flash | gpt-5.1 | claude-sonnet-5 |
|---|---:|---:|---:|
| **Taxa de sucesso** | **4/4** | **4/4** | **4/4** |
| Latência média | **42,0 s** | 62,3 s | 117,5 s |
| Custo das 4 gerações | **US$ 0,071** | US$ 0,280 | US$ 0,647 |
| Citações sem lastro (média) | 1,8 | **0,2** | 1,8 |
| **Citações sem lastro (taxa)** | 23% | **6%** | 24% |
| Citações emitidas (total) | 31 | **18** | 29 |
| Issues bloqueantes de escopo | 0,2 | **0** | **0** |
| Normas inexistentes | **0** | **0** | **0** |
| Adesão à âncora (média) | 0,30 | 0,30 | 0,30 |
| Padrão de resposta (chars) | 3.590 | 12.380 | 6.986 |

#### O aviso do doc 06 §7 não se reproduziu

A medição de 10/08 no serviço oral registrou o modelo forte **falhando em dois
terços das execuções**, e era esse o risco que justificava medir os dois eixos.
Aqui os três candidatos fizeram **4/4**. O eixo de confiabilidade, que era o
decisivo lá, não separou ninguém aqui — provavelmente porque a `RetryPolicy` da
F0.3 e a degradação da F0.4 entraram no meio.

Medir os dois eixos continuou valendo a pena: foi assim que se soube que ele
deixou de discriminar.

#### O que separou os candidatos foi lastro, não tamanho

`gpt-5.1` cita **menos** (18 contra 31) e erra muito menos (6% contra 23%).
Seletividade, não verbosidade — e note que ele faz isso escrevendo o padrão de
resposta **mais longo** dos três, 3,4× o do Gemini. Escrever mais e citar menos,
com o que cita lastreado, é exatamente o comportamento desejado.

`claude-sonnet-5` custa 9× o Gemini e 2,3× o gpt-5.1, leva 2,8× mais tempo, e
na taxa de citação sem lastro **empata com o Gemini** (24% contra 23%). Nestas
quatro execuções ele não se paga.

A adesão à âncora foi **0,30 nos três** — a injeção da F6 funciona igual
independente do modelo, o que é um bom sinal sobre o prompt e um mau sinal
sobre a métrica: se ela não distingue três modelos tão diferentes, mede mais o
prompt que o modelo.

> ### Recomendação: cenário misto, como o doc 06 §7 previu
>
> O doc antecipou que o modelo forte ajuda onde há **raciocínio jurídico
> encadeado** e quase nada onde a tarefa é formatação. Os dados sustentam isso,
> e a etapa onde a diferença aparece é `gerar_resposta` — é lá que as citações
> nascem, e é a taxa de citação sem lastro que separa os candidatos.
>
> Trocar o pipeline inteiro para `gpt-5.1` custaria ~4× (US$ 0,071 → US$ 0,280
> por 4 gerações). Trocar **só `gerar_resposta`** captura a maior parte do ganho
> por uma fração do custo.
>
> **Não implementado**: a troca por etapa exige um `LLM_MODEL_*` por nó, e a
> amostra é de quatro execuções por candidato. Antes de mexer no pipeline de
> produção, vale repetir a comparação restrita a `gerar_resposta`, com n maior.
> Fica registrado como a próxima decisão de modelo, com o dado que a sustenta.

**A troca é uma linha de configuração, agora de fato.** `LLM_MODEL_GERACAO`
sobrescreve o modelo sem editar código — antes era uma linha de **código**, e
comparar candidatos exigia editar o módulo entre execuções, o que deixa a
edição fora do rastro da medição.

### F10 — Agente avaliador (correção da resposta do aluno)

| ID | Entrega | Status | Data | Commit | Testes | Evidência |
|---|---|---|---|---|---|---|
| F10.1 | `POST /corrigir-questao` (+ async, `/questoes`, `/correcoes`) | concluído | 2026-11-27 | `9e57391` | suíte → **712 passed** (285 novos em `test_correcao_*`) | 3 correções reais locais + produção, ver nota F10 |

**Nota F10 — o que entrou, e onde divergiu do doc 05.**

O doc 05 é o desenho; o que mudou na implementação está na seção 5 (desvios 12–16).
Resumo do comportamento medido em três correções reais (Gemini 3 Flash, 27/11/2026):

| Resposta | Modalidade | Nota | Quesitos | Trechos citados / não localizados | Tempo | Tokens |
|---|---|---:|---:|---|---:|---:|
| Boa, cobre o espelho | padrão | 10,0 | 3 + 1 n/a | 5 / 0 | 12,8 s | 20,3 mil |
| Com 5 erros plantados | padrão | 0,71 | 3 + 1 n/a | 8 / 0 | 17,8 s | 20,6 mil |
| Apelação sem petição de interposição | peça | 3,01 | 22 + 1 n/a | 15 / 0 | 36,8 s | 68,1 mil |

Os cinco erros plantados (STF no lugar do STJ, AP 937 aplicada a magistrado,
aposentadoria inventada, Lei 10.628/2002 declarada inconstitucional, negar a
distinção eletivo × vitalício) foram **todos** apontados, cada um com linha e
trecho conferidos. Na apelação, a ausência da interposição derrubou os quesitos
fixos certos (F01, F02, F06, F07) e o prazo prescricional de suspensão aplicado
a demissão, com lei federal em caso municipal, foi apontado como erro jurídico.

**A primeira rodada achou um defeito de régua, corrigido antes do deploy.** O
quesito de paragrafação descontava a falta dos rótulos "Fundamentação Legal /
Síntese" — que são formato de apresentação do espelho, não exigência ao
candidato — e descontava erro jurídico, que já é cobrado nos quesitos de
conteúdo. Corrigido no prompt (regra 11 do método e regra 5 do checklist) e no
código (questão `padrao` não recebe checklist estrutural).

**Limite conhecido.** Uma resposta boa tirou 10,0: é o que se espera dela, mas
é também o sintoma de complacência que o doc 05 §6 manda vigiar. A régua
**não está calibrada** contra corretor humano (`metadados.modo = "observacao"`);
cada correção é gravada em `outputs/correcoes/` com o texto corrigido
justamente para permitir a calibração de 20 respostas do §6.4.

---

## 2. Painel de métricas

Medido pelo harness (`scripts/harness_baseline.py`), sempre nas mesmas
configurações. Cada coluna é uma execução datada do mesmo comando.

| Métrica | Baseline | pós-F2b | pós-F4 | pós-F6 | **Final** |
|---|---|---|---|---|---|
| Data da medição | 2026-08-17 | 2026-08-18 | 2026-08-18 | 2026-08-18 | **2026-08-20** |
| Execuções bem-sucedidas | **10/10** | **10/10** | **10/10** | **10/10** | **10/10** |
| **Jurisprudência recuperada usada na questão** | *não medido* | *não medido* | **0/7** | **3/6** | **2/7** ¹ |
| ↳ *adesão à âncora (mediana)* | — | — | — | — | **28%** |
| **Vazamento de spoiler no enunciado** | *não medido* | *não medido* | *não medido* | **0 em 6** | *não medido* ² |
| Citações sem lastro | *não medido* | *não medido* | *não medido* | *não medido* | **1,5** |
| Normas citadas por questão | *não medido* | 2,0 | 1,9 | 1,4 | 1,3 |
| Normas com vigência apurada | *não medido* | 1,6 | 1,5 | 1,2 | 1,0 |
| **Normas inexistentes (invenção)** | *não medido* | **1 em 10** | 0 em 10 | **0 em 10** | **0 em 10** |
| Dispositivos revogados citados | *não medido* | **0** | **0** | **0** | **0** |
| Issues bloqueantes de escopo | *não medido* | *não medido* | *não medido* | *não medido* | **0,1** ³ |
| Âncora recuperada (disponibilidade) | — | — | 7/10 | 6/10 | **7/10** |
| Referências RAG por geração | 8,8 | 8,8 | 8,8 | 8,8 | 8,8 |
| Tokens por geração (entrada / saída) | 19.320 / 1.889 | 19.353 / 1.896 | 19.392 / 1.856 | 23.502 / 1.785 | 22.410 / 1.756 |
| Latência p50 · p95 | 25,5 s · 31,1 s | 31,3 s · 37,5 s | 35,2 s · 47,1 s | 43,5 s · 90,5 s | 31,1 s · 120,4 s |

¹ **`2/7` não é regressão — é o limiar mordendo o meio da distribuição.** Os
sete valores de adesão medidos foram **24, 24, 28, 28, 32, 40 e 72%**. Cinco
deles estão a menos de dez pontos do corte de 33%, e dois ficaram a **um ponto**
dele. Ler a queda de `3/6` para `2/7` como piora é ler ruído.

Foi essa distribuição que motivou o ajuste da régua descrito abaixo. A hipótese
anterior — de que o limiar era mal calibrado **para peça** — **não se
confirmou**: neste lote as duas melhores adesões (40% e 72%) são justamente as
duas peças, e as piores são `padrao` e `parecer`. O problema não é a modalidade,
é transformar uma grandeza contínua em booleano perto da fronteira.

² O harness não mede vazamento de spoiler; o `0 em 6` da coluna pós-F6 veio de
inspeção manual. Repetir o número sem repetir a inspeção seria inventar medição.

³ **A primeira issue bloqueante de escopo desde que o gate foi ligado — e é
falso positivo.** Ver a análise na nota F9.1.

### Nota F9.1 — o lote fechou, e três coisas apareceram

**10 de 10.** O lote anterior parou em 7/10 por saldo do OpenRouter
(preservado em [`baseline/final-parcial-402.json`](baseline/final-parcial-402.json)).
Com crédito, as três peças que faltavam rodaram e nenhuma falhou.

#### A primeira issue bloqueante de escopo é falso positivo

`Direito Civil · padrao`, `pergunta_2`, rótulo *teoria da ponderação*,
evidência `proporcionalidade`. A pergunta dizia:

> *"…de que forma a gravidade da culpa do agente e a extensão do dano (art. 944
> do Código Civil) devem ser sopesadas para garantir a **proporcionalidade** da
> verba indenizatória?"*

Isso é a fórmula corrente de arbitramento de dano moral, não invocação da
teoria constitucional da ponderação. A âncora tratava do mesmíssimo assunto
(dano extrapatrimonial por morte de animal de estimação) e apenas não escreve a
palavra.

É a mesma espécie do caso "procuradoria" que o doc 04 §2 relata — termo
corrente confundido com regime jurídico. **Corrigido**: `proporcionalidade` e
`razoabilidade` sozinhas deixaram de abrir o escopo controlado, exatamente como
o módulo já havia decidido para o verbo "ponderar"; só a invocação doutrinária
explícita (`princípio da proporcionalidade`, `proporcionalidade em sentido
estrito`, `necessidade e adequação`) dispara. Quatro testes de regressão usam a
pergunta real, e dois deles garantem que a régua foi **estreitada, não
desligada**.

> O número `0,1` fica registrado como medido. Repetido o lote com a correção,
> ele daria `0` — mas isso é previsão, não medição, e o painel só registra o
> segundo.

#### A âncora está fazendo trabalho que a métrica de adesão não vê

Cruzando presença de âncora com citações sem lastro nas dez execuções:

| | execuções | citações sem lastro (média) |
|---|---:|---:|
| **com** âncora | 7 | **0,9** |
| **sem** âncora | 3 | **3,0** |

As duas piores execuções do lote (4 e 5 citações sem lastro) são justamente as
duas que não recuperaram âncora. É evidência mais forte do valor da âncora do
que a sobreposição de vocabulário — e sugere que *"citações sem lastro"* talvez
seja a melhor linha-resumo do projeto, não a adesão.

#### O ajuste da régua, enfim feito

O harness passou a reportar `aderencia_ancora` (contínua) por execução, mais
mediana e a lista de valores no resumo. O limiar de 33% **foi mantido** para
não quebrar a comparabilidade das cinco colunas anteriores: a fração diz quantos
passaram, a distribuição diz o quanto se passou perto. Sem ela, um lote inteiro
a 32% e outro a 5% aparecem idênticos — ambos "0/7".

#### `max_tokens`, aplicado agora que o lote fechou

Nenhum dos dois modelos definia `max_tokens`, então valia o teto do Gemini 3
Flash — **65.536** — e o OpenRouter reserva crédito para esse pior caso a cada
chamada. Foi o que interrompeu o lote de 18/08: havia saldo de sobra para o que
a geração consome, e faltava saldo para a *reserva*.

Aplicado `MAX_TOKENS_GERACAO = 16.384`, ajustável por `LLM_MAX_TOKENS_GERACAO`.
O número vem de medição, não de gosto: a maior geração inteira já observada
somou **14.762** tokens de saída (claude-sonnet-5, recurso extraordinário)
distribuídos em cinco chamadas, e nenhuma chamada isolada chega perto do teto.
Reduz a reserva em 4×. Verificado em geração real depois da mudança: 1.609
tokens de saída, sem truncamento, quatro gates verdes.

> ### ✅ `0/7` → `3/6` — a integração aconteceu
>
> A âncora deixou de ser material congelado e ignorado. Distribuição de adesão
> nas 6 execuções que produziram âncora:
>
> | Configuração | Adesão | Vazamento |
> |---|---:|---|
> | Direito Civil · `padrao` | **60%** | ✅ limpo |
> | Direito Tributário · `peca/recurso_especial` | **40%** | ✅ limpo |
> | Direito Constitucional · `peca/recurso_extraordinario` | **36%** | ✅ limpo |
> | Direito Tributário · `parecer` | 28% | ✅ limpo |
> | Direito Processual Civil · `peca/peticao_inicial` | 8% | ✅ limpo |
> | Direito Processual Civil · `peca/agravo_instrumento` | 8% | ✅ limpo |
>
> **Zero vazamento em todas as seis** — nenhum enunciado citou tribunal, tese,
> número de processo ou "repercussão geral". O anti-spoiler segurou em todas as
> modalidades, que era o risco de trocar um defeito por outro.
>
> #### ⚠️ Uma limitação da própria métrica, que os dados expuseram
>
> Os dois piores casos (8%) são **ambos peça**, e isso não é coincidência: para
> `peca` a consulta é **processual** por desenho ("agravo de instrumento
> cabimento rol taxativo"), então a âncora informa o **cabimento e o rito**,
> enquanto o texto de apoio narra os **fatos** do caso. A âncora contribui
> legitimamente menos vocabulário para o enredo.
>
> O limiar de 33% foi calibrado pensando em `padrao`. Para peça ele mede a
> coisa errada — a adesão que importa ali é entre a âncora e o **comando**, não
> entre a âncora e a narrativa. Fica registrado como ajuste a fazer, e não
> corrigido agora para não mexer na régua no mesmo lote em que ela é usada.
>
> Referência do serviço oral, depois da injeção: **4 de 5**.
>
> Quatro das dez execuções não produziram âncora — disponibilidade de fonte em
> 60%, não defeito de integração.

> ### 🎯 `0/7` — o número que a F6 existiu para mudar
>
> Sete das dez execuções produziram âncora. Em **nenhuma** os termos
> distintivos dela aparecem no texto de apoio gerado.
>
> **Isso é o resultado esperado, e é a razão de a métrica existir.** A âncora é
> pesquisada em fonte oficial, escolhida por autoridade, congelada, persistida
> e auditada — e nenhum prompt a lê. É exatamente o estado em que o serviço
> oral ficou por semanas, com `fontes_jurisprudenciais_usadas` voltando vazio
> em execuções auditadas: *guardar a evidência no estado não é integrá-la*.
>
> As três execuções sem âncora medem disponibilidade de fonte, não defeito.
>
> A referência do oral, depois da injeção, foi **4 de 5**.

Leitura da coluna pós-F2b:

- **"Normas inexistentes" é a linha nova que já entrega valor.** Uma citação
  fabricada por lote de dez — `Lei nº 4.567/2022` nesta rodada,
  `Lei 4.500/2022` na anterior. Nenhuma das duas existe, e antes da F2b elas
  passariam direto para o candidato.
- **Dispositivos revogados: zero medido**, não "não medido". É o número que
  decide se o gate de norma revogada da F8 deve bloquear ou permanecer em
  observação — e, por ora, ele diz que o problema é raro neste corpus.
- **A diferença entre 2,0 citadas e 1,6 apuradas não é falha.** São normas
  citadas sem artigo: sem dispositivo não há vigência a apurar.
- **Latência +23% no p50** (25,5 s → 31,3 s), o custo das consultas HTTP. Cada
  norma custa até duas requisições, e o cache de 12 h ainda não tem histórico
  para amortizar.

*não medido* = o módulo responsável ainda não foi portado. **Não é zero**: zero
seria medido e deu zero. A linha de base honesta precisa dessa distinção.

> **Duas linhas saem de *não medido* na coluna Final.** "Citações sem lastro" e
> "Issues bloqueantes de escopo" passaram a ser produzidas pelo nó
> `avaliar_gates` da F8. Elas estavam vazias porque os validadores da F5 nunca
> eram chamados, e não porque faltasse métrica — o harness já sabia lê-las
> desde a F0.5. Ver a nota da F8.

> **A linha em negrito é a que importa.** Ela mede se a integração está de
> fato acontecendo. No serviço oral, foi ela que revelou que a pesquisa em
> fonte oficial era paga e ignorada — bundle perfeito, âncora escolhida,
> auditoria completa, e o gerador escolhendo o tema por conta própria.
> **Se ela continuar vazia depois de ligar as fontes, o resto das métricas não
> significa nada** (doc 04 §5).

### Antes e depois, neste repositório

Linha de base de 17/08 contra a medição final de 18/08, no mesmo comando e na
mesma matriz. Só as linhas em que as duas colunas existem.

| Medida | Antes (F0) | Depois (Final) | |
|---|---|---|---|
| **Jurisprudência recuperada usada na questão** | *nenhuma fonte oficial existia* | **2/7** (mediana de adesão 28%) | ⬆ |
| **Normas inexistentes citadas (invenção)** | *não verificável* | **0** | ⬆ |
| **Citações sem lastro** | *não verificável* | **1,5 por questão** | ⚑ agora medível |
| **Issues bloqueantes de escopo** | *não verificável* | **0** | ⬆ |
| **Dispositivos revogados citados** | *não verificável* | **0** | ⬆ |
| Referências RAG por geração | 8,8 | 8,9 | = |
| Tokens de entrada por geração | 19.320 | 22.410 | ⬇ +16% |
| Latência p50 | 25,5 s | 31,1 s | ⬇ +22% |

As cinco primeiras linhas não têm número "antes" porque **não havia como
apurá-las**: a busca vetorial estava fora do ar (F0.5/F0.8), nenhuma fonte
oficial era consultada e nenhum validador era chamado. O ganho não é uma
melhora de percentual — é a passagem de *não verificável* para *verificado*.

O custo está nas duas últimas linhas: +16% de entrada e +22% de latência p50,
pagos em consulta HTTP a fonte oficial e no material de âncora que passou a
viajar nos quatro prompts. É o preço da fundamentação, e ele é conhecido.

> **A linha `1,5` merece leitura cuidadosa.** Ela não é uma piora: antes valia
> *não medido*. É a primeira contagem de quantas citações do padrão de resposta
> não se encontram em nenhuma fonte recuperada.
>
> O que ela correlaciona **não** é modalidade, é **presença de âncora**: 0,9 nas
> sete execuções com âncora contra 3,0 nas três sem. As duas piores do lote (4 e
> 5 citações sem lastro) são as duas sem âncora. É a evidência mais direta de
> que a pesquisa oficial está reduzindo invenção — mais direta, inclusive, que a
> métrica de adesão de vocabulário.
>
> A comparação entre modelos (F9.3) mostrou que ela também é a linha que melhor
> separa candidatos: 6% de taxa no `gpt-5.1` contra 23% no modelo atual, com os
> dois eixos de confiabilidade empatados.

Referência do serviço oral, medida em 10/08/2026, para calibrar expectativa:

| Medida | Antes | Depois |
|---|---|---|
| Execuções bem-sucedidas | 3/6 | 5/5 |
| Jurisprudência usada na questão | 0/2 | 4/5 |
| Citações sem lastro | 1 em 4 | 1 em 15 |
| Issues bloqueantes de escopo | 2 por questão | 0 |

---

## 3. Cobertura por modalidade

O orçamento de execuções obriga regressão **por amostragem** (doc 06 §7):
três disciplinas fixas representando famílias diferentes (constitucional,
civil, processual) mais uma sorteada por rodada. Esta matriz existe para que
a peça mais rara não passe meses sem ser exercitada.

| # | Modalidade | Subtipo | Última execução | Status | Defeito observado |
|---|---|---|---|---|---|
| 1 | `padrao` | — | 2026-08-18 | ✅ 2/2 (Constitucional, Civil) | — |
| 2 | `parecer` | — | 2026-08-18 | ✅ 2/2 (Administrativo, Tributário) | — |
| 3 | `peca` | `peticao_inicial` | 2026-08-18 | ✅ Processual Civil | sem âncora nesta rodada |
| 4 | `peca` | `contestacao` | 2026-08-18 | ✅ Civil | sem âncora nesta rodada |
| 5 | `peca` | `apelacao` | 2026-08-18 | ✅ Administrativo | sem âncora nesta rodada |
| 6 | `peca` | `agravo_instrumento` | 2026-08-18 | ⚠️ **não exercitada no lote final** | 402 do OpenRouter; verificada à parte na F8, com âncora do STJ |
| 7 | `peca` | `recurso_especial` | 2026-08-18 | ⚠️ **não exercitada no lote final** | 402 do OpenRouter |
| 8 | `peca` | `recurso_extraordinario` | 2026-08-18 | ⚠️ **não exercitada no lote final** | 402 do OpenRouter |

> **Três subtipos de peça ficaram sem cobertura no lote final**, e é exatamente
> contra isso que esta matriz existe: a peça mais rara é a que passa meses sem
> ser exercitada. As três precisam rodar assim que houver crédito, antes de a
> F9.1 sair de `parcial`.

As 8 configurações passaram na linha de base. `apelacao`, que
`scripts/test_peca_types.py` pulava com a nota "already known to fail",
**passou** — em 26,1 s e com 9 referências RAG. Ou a falha era consequência da
busca vetorial morta, ou já havia sido corrigida sem que a nota fosse
atualizada.

---

## 4. Registro de decisões

| Data | Decisão | Motivo | Quem |
|---|---|---|---|
| 2026-08-17 | Escopo: só o pipeline de geração; agente avaliador (doc 05) fica para depois | Ele depende de `citation_validator` e dos clientes Senado/jurisprudencias.ai, que só existem ao fim da F5 | Pedro |
| 2026-08-17 | Usar **jurisprudencias.ai e STJ Dados Abertos**, as duas | Uma cobre a falha da outra. STJ é `official_primary` e vence a disputa por âncora; jurisprudencias.ai cobre STF e busca por texto livre, que o STJ não oferece. Ambas são fonte de verdade para a geração inteira | Pedro |
| 2026-08-17 | Portar só `citation_validator` e `document_scope_validator`; `publication_gate` fica para decisão futura | Os 20 gates arrastam ~1.100 linhas modeladas para questão oral. `VERBOS_DE_COMANDO` não tem "interponha"/"conteste"/"opine", então toda peça e todo parecer seriam reprovados sem reescrita | Pedro |
| 2026-08-18 | Gates nascem e **permanecem** em observação; `MODO_OBSERVACAO` é constante de módulo, não variável de ambiente | Zero dispositivos revogados em quatro lotes e zero issues bloqueantes de escopo em 7 execuções — nenhum sinal que justifique bloquear. E ligar o bloqueio deve ser commit revisável, não valor que alguém muda em produção | Claude, sobre os dados |
| 2026-08-18 | **`EVIDENCE_POLICY` fica em `corpus_anchored`** | As 3 âncoras produzidas no lote final já satisfazem `strict` — migrar seria no-op. O gargalo medido é ausência de âncora (4 em 7), não qualidade dela. Ver nota F9.2 | Claude, sobre os dados |
| 2026-11-27 | F10 entra no escopo: rota de correção em produção | Pedido explícito; nenhum usuário na ferramenta no momento, então o deploy direto em `main` foi autorizado | Pedro |
| 2026-11-27 | Espelho buscado pelo id num repositório em arquivo no volume `outputs/`, com `questao_json` como fallback | Questões nunca foram persistidas em banco, e o PostgREST do Supabase self-hosted responde 503 | Pedro |
| 2026-11-27 | Nota + apontamentos devolvidos ao aluno, régua em modo observação | Nota calculada por código; calibração contra humano pendente | Pedro |

---

## 5. Desvios do documento de transferência

Onde a implementação divergiu da especificação, e por quê. Serve para que a
próxima pessoa não "corrija" de volta.

| # | Documento | O que ele diz | O que foi feito | Motivo |
|---|---|---|---|---|
| 1 | 03 §2 | `httpx>=0.27,<1.0` | `httpx==0.28.1` | `supabase`/`postgrest` limitam a `<0.29`. O pin do documento permitiria 0.29+ e **quebraria o supabase** |
| 2 | 03 §3 | `evidence_bundle: Optional[EvidenceBundle]` no `FlowState` | Só `context_id`/`hash`/resumo no estado; bundle persistido uma vez no cache | `create_state_update` serializa o estado inteiro a cada nó e `track_state` grava snapshot completo em disco a cada nó → 0,5–2,5 MB por geração de inteiro teor pago num volume de log. É o que o doc 07 §1 já prescrevia ("a geração recebe apenas `context_id`") |
| 3 | 03 §5 | Duas variáveis novas (`material_ancora`, `contexto_legislacao`) + prosa colada nos 8 arquivos | Uma variável `bloco_evidencia`, montada por função parametrizada | Valores não são reescaneados por placeholder: uma `{` na prosa deixa de virar `KeyError` na formatação. E a prosa passa a viver num lugar só, em vez de 8 cópias que divergem na primeira correção |
| 4 | 01 §2 / 04 §1 | Ambos chamam a função de `extrair_citacoes` | `extrair_citacoes_de_norma` / `extrair_citacoes_do_texto` | São **duas funções diferentes** no repo de origem (`senado_legis.py:209` e `citation_validator.py:242`), com modelos de retorno distintos. Com o mesmo nome, um import sombreia o outro |
| 5 | 02 §3 | `bundle_tem_lastro_suficiente` usa `MINIMO_PALAVRAS_CONTEUDO` | Assinatura passa a `(bundle, *, minimo: int)` | A constante é a **mesma** que decide `content_verified` por item (`source_verifier.py:26` e `:115`). Subi-la para 400/600/800 rebaixaria todo item legítimo e contradiria o doc 07 §6 |
| 6 | 03 §4.1 | `model_copy(update={"full_text": recorte})` na âncora truncada | Idem + `sha256=""` e `metadata["truncated"]=True` | `model_copy` não revalida: a cópia truncada manteria o sha256 do texto íntegro. Se ela alcançar o estado, o verificador atesta um hash que não corresponde ao texto |
| 7 | 04 §2 | 20 gates de publicação | Só `citation_validator` + `document_scope_validator` | Decisão registrada na seção 4 |
| 8 | 03 §8 | `RESEARCH_CACHE_DIR=/data/cache/research` | `/app/.cache/research`, volume nomeado `research-cache` | O container roda como uid 10001 com diretórios criados via `install -d --owner app --mode 0750`. Um caminho fora de `/app` sem o mesmo tratamento não seria gravável |
| 9 | 04 §2 | `gate_revoked_law_use(ctx, politica)` recebe a política | `gate_norma_revogada(legislacao_consultada)`, com `MODO_OBSERVACAO` como constante de módulo | Política por parâmetro convida a virar variável de ambiente. Ligar o bloqueio é decisão tomada sobre a série histórica do painel e deve ser **commit revisável**, não valor que alguém muda em produção sem revisão. Há teste que falha se a constante virar `False` |
| 10 | 04 §2 | Dois gates nesta fase (revogada e lastro) | Quatro: acrescentados `unsupported_legal_citation` e `document_scope_extrapolation` | Não é ampliação de escopo: são os dois validadores da F5, que estavam portados e nunca chamados. Sem ligá-los, duas linhas do painel continuariam *não medido* — e a F8 entregaria gate sem entregar medição |
| 11 | 02 §3 / 07 §1 | O lastro de jurisprudência vem do bundle | União de duas vias: bundle relido do disco **e** `material_ancora` | O bundle não viaja no estado (desvio 2) e sua persistência pode falhar — falhou na primeira verificação real. A âncora renderizada está sempre no estado e é, por definição, o texto que os prompts receberam. Sem ela, a citação do acórdão que ancorou a questão é contada como invenção |
| 12 | 05 §3 | `StateGraph` próprio com 8 nós | Função assíncrona com fan-out (`grading/grader.py`) | É um fan-out de chamadas independentes seguido de agregação, sem ramificação nem estado entre etapas. O que o grafo daria (retry por nó) está em `_chamar_llm_json`, com o mesmo `erro_transitorio` da geração |
| 13 | 05 §3 | "Um quesito por chamada" para todos | Um por chamada só nos **específicos**; os fixos vão num checklist único | Os fixos de parecer e peça são binários de presença (até 17 na peça). O nivelamento acontece no juízo graduado 0–4; 17 chamadas para 17 presenças multiplicariam custo e exposição a erro transitório sem ganho |
| 14 | 05 §2 | Entrada recebe a questão inteira no corpo | Entrada recebe `id_questao` + arquivo; a questão vem do repositório, com `questao_json` como fallback | Pedido do usuário: a rota puxa o espelho pelo id. Questões anteriores à F10 são achadas pela varredura de `outputs/questao_output_*.json` e migradas sob demanda |
| 15 | 05 §3 | `verificar_citacoes_aluno` com Senado **e** jurisprudencias.ai | Só Senado (vigência), com teto de 15 s | A cota de busca da jurisprudencias.ai é de 5/dia no plano atual e já é disputada pela geração. A vigência do Senado é sem autenticação. Vira sinalização, nunca desconto |
| 16 | 05 §3 | `analisar_forma` mede `respeito_margens` pelo editor | `respeito_margens` vira `nao_avaliavel` e sai da nota | Não há editor com métrica de linha na entrada; num arquivo digitado a margem não existe |

---

## 6. Checklist de aceite (doc 07 §9)

Antes de liberar em produção. Marcar apenas com evidência anexada.

Conferido em 19/08/2026 contra a suíte e as medições. **Marcado só o que um
teste nomeado prova**; o resto fica aberto, com o que existe e o que falta.

- [x] Suíte unitária cobre **tag forjada** (tag constitucional + conteúdo penal → rejeitar)
      — `test_judgment_coherence.py::TestTagNaoEProva::test_tag_constitucional_com_conteudo_penal_e_rejeitada`
- [x] Suíte cobre **tema errado** (matéria correta + tema diferente → rejeitar)
      — `TestTemaEDisciplina::test_materia_certa_mas_tema_diferente_e_rejeitada`
- [ ] Suíte cobre **trecho que cita paradigma sem ser o leading case** (→ aceitar com `citation_caveat`)
      — **não coberto.** Não há `citation_caveat` no código portado; é o único
      dos cinco casos mínimos do doc 07 §5 que ficou de fora
- [x] Suíte cobre **tag errada com título/conteúdo corretos** (→ aceitar e corrigir a classificação)
      — `TestTagNaoEProva::test_tag_errada_com_conteudo_certo_e_aceita`
- [x] Suíte cobre **cobertura limítrofe com disciplina concorrente forte** (→ rejeitar)
      — `TestTemaEDisciplina::test_disciplina_concorrente_forte_rejeita`
- [ ] Contexto pode ser preparado e consultado **sem gerar questão**
      — a capacidade existe (`preparar_contexto_geracao` é chamado isolado em
      `test_preparar_contexto.py`), mas **não há ponto de entrada** que a
      exponha: nem CLI, nem endpoint. Só de dentro de um teste
- [ ] Duas gerações com o mesmo `context_id` usam o mesmo **hash**
      — `test_evidence_contracts.py::test_sha256_da_ancora_e_estavel` prova que o
      hash sobrevive a 10 round-trips do estado, que é o risco desta arquitetura.
      **Não** existe teste de duas gerações distintas partilhando `context_id`,
      porque não há como reusar um contexto: cada execução monta o seu
- [x] **Nenhuma ferramenta é chamada depois do congelamento** — *reescrito como
      "nenhuma ferramenta altera o material de geração depois do congelamento"*
      — `TestImutabilidadeDoMaterialCongelado`. Ver a discussão abaixo: a letra
      do item é violada por desenho, o invariante que importa passou a ter teste
- [ ] Toda citação tem fonte identificada
      — agora **medido**, e o número é 1,4 citação sem lastro por questão
      (coluna Final). As verificadas registram `fonte_verificadora`; as demais
      vão para `citacoes.nao_verificadas` com `fonte: null`
- [x] Nenhuma decisão secundária é descrita como inteiro teor (`summary`/`excerpt` no máximo `identity_verified`)
      — `test_evidence_contracts.py::test_verificacao_exige_texto` trava no
      modelo: `identity_verified` e `content_verified` levantam sem `full_text`.
      Confirmado contra a API real na F3.2 (trechos de 45 e 75 palavras)
- [x] Pergunta e resposta permanecem dentro do material aceito
      — `document_scope_validator` ligado ao fluxo na F8; **0 issues
      bloqueantes** em 7 execuções medidas, contra 2 por questão no oral
- [ ] **Parecer e peça citam somente dispositivos verificados**
      — **não satisfeito e agora quantificado**: as peças do lote final citam de
      2 a 4 dispositivos sem lastro, contra 0 a 1 em `padrao`/`parecer`. É o
      caso de uso que mais precisa do gate e o que mais falha nele
- [x] Log mostra IDs aceitos/rejeitados e os motivos
      — árvore do `research_logger` verificada em execução real (F7.1), com os
      quatro estados distintos, mais `rejected_items` no bundle e o veredicto de
      cada gate em `evidencias_auditoria.gates`
- [ ] Teste humano confirma a matéria **pelo conteúdo**, sem olhar as tags
      — **depende de pessoa, não de suíte.** O automatizado equivalente existe
      (`test_avaliacao_nao_le_as_tags`, que afirma veredicto idêntico para o
      mesmo texto com tags opostas), mas não substitui a conferência humana

**Placar: 7 de 14 com evidência.** Dos 7 abertos, três são trabalho de código
(`citation_caveat`, ponto de entrada para preparar contexto, lastro de
dispositivo em peça), dois são medições que passaram a existir e ainda não
atingiram a meta, um depende de pessoa e um é impossível como escrito (reuso de
`context_id`).

### O item 8 merece decisão explícita, não um "x" complacente

*"Nenhuma ferramenta é chamada depois do congelamento"* nasceu para impedir que
a geração troque o material no meio do caminho — o defeito em que a pergunta
sai de um acórdão e a resposta de outro.

`verificar_legislacao_citada` chama rede depois do freeze, mas faz o oposto
disso: varre **o texto já produzido** e apura a vigência do que o modelo citou.
Nada do que ela traz volta a prompt algum; o resultado vai para
`legislacao_consultada` e para a auditoria.

Havia duas saídas:

- **Reescrever o item** para *"nenhuma ferramenta altera o material de geração
  depois do congelamento"*, que é o invariante que se quer de fato.
- **Mover a verificação de legislação para fora do grafo**, como etapa de
  pós-processamento. Mais fiel à letra, mas tiraria do JSON final o dado que
  produz a métrica de norma inexistente — a linha que pegou `Lei 4.500/2022`.

**Adotada a primeira, com teste** (`TestImutabilidadeDoMaterialCongelado`, em
`test_preparar_contexto.py`). Ele **varre o grafo real** a partir de
`preparar_contexto_geracao`, e para cada nó posterior lê por AST as chaves do
dict `updates` do wrapper, exigindo que nenhuma delas seja material congelado
(`material_ancora`, `contexto_pesquisa`, `resumo_evidencia`,
`generation_context_id`, `generation_context_hash`).

Varrer o grafo em vez de listar nós é o que faz o teste **crescer sozinho**: um
nó inserido depois do congelamento entra na verificação sem ninguém lembrar de
atualizar o teste — que é exatamente como esta suíte deixou de cobrir coisas no
passado. Estado apurado hoje:

| Nó posterior ao congelamento | escreve |
|---|---|
| `gerar_texto_apoio` | `texto_apoio`, `tipo_texto_apoio` |
| `gerar_perguntas` | `perguntas` |
| `gerar_resposta` | `padrao_resposta` |
| `verificar_legislacao_citada` | `legislacao_consultada`, `contexto_legislacao`, `fontes_com_falha` |
| `gerar_quesitos` | `quesitos_variaveis` |
| `avaliar_gates` | `auditoria_validacao` |
| `formatar_questao` | `questao_final` |

Nenhum toca no material congelado. Há ainda um teste comportamental sobre
`avaliar_gates` — o nó que **lê** o material para validar —, porque ler não
pode virar escrever.

### Lições do serviço oral que este checklist existe para não repetir

0. **Guardar a evidência no estado não é integrá-la.** O erro mais caro do
   projeto e o mais fácil de repetir. A âncora precisa entrar no prompt como
   *o tema*, não como contexto adicional.
1. **Fonte que falha não pode virar espaço em branco.** Vazio é lido pelo
   modelo como licença para completar de memória. O retorno é sempre uma
   instrução explícita.
2. **Gate novo nasce em modo observação.** Bloquear no primeiro dia, sem série
   histórica, ensina a equipe a ignorar o gate.
5. **Falso positivo custa mais caro que falso negativo.** Um gate que reprova
   questão boa acaba desligado — e aí deixa de pegar o caso real.
6. **Toda melhoria de lastro cria um vazamento novo.** Dar o acórdão ao
   gerador fez o enunciado entregar a resposta. Melhorar a fundamentação e
   proteger o enunciado entram juntos.
8. **Tag é pista, não prova.** A identidade explícita do documento prevalece
   sobre metadados conflitantes.
