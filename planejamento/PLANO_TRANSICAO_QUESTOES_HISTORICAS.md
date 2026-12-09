# Plano executável: questões subjetivas a partir de provas históricas

**Escopo:** corpus de questões a partir do `Compilado.pdf`, seleção no LangGraph, fundamentação por modalidade, espelho com fontes e regressão do corretor. Arquitetura atual do grafo: [`docs/arquitetura/01-macro-geracao.html`](../docs/arquitetura/01-macro-geracao.html) e [`02-micro-agentes-ia.html`](../docs/arquitetura/02-micro-agentes-ia.html). A documentação da transferência anterior (`tranferencia-subjetivas/`) foi concluída e removida; não serve de referência.

## Direção atual (02/12/2026, decisão do Pedro) — prevalece sobre o restante deste documento

**Objetivo:** nas questões de **peça** (os 6 subtipos de `TipoPeca`), a resposta passa a ter duas partes: (1) a **peça escrita para o caso** da questão e (2) uma **explicação teórica** do que foi colocado na peça (por que aquele cabimento, rito, competência, tese e pedido), ambas fundamentadas em jurisprudência buscada na **Exordial** e em legislação das fontes oficiais já integradas. `padrao` e `parecer` ficam como estão.

| Decisão | Valor |
| --- | --- |
| Escopo | Só `tipo_questao = peca`, nos 6 subtipos. Começar por um subtipo piloto e só depois habilitar os demais um a um |
| Saída | `padrao_resposta` continua sendo a peça modelo — o corretor não muda. A explicação teórica vai num **campo novo** (`explicacao_teorica`), com as jurisprudências citadas e seus links |
| Jurisprudência | Adaptador novo da Exordial (API v2), ao lado de jurisprudencias.ai, STJ Dados Abertos e DataJud, sem substituí-los. Teto inicial de 3 chamadas faturáveis por geração (R$ 0,15 cada: busca ou detalhe) |
| Corpus do Compilado | Usado **só como calibragem de estilo** (enunciado, estrutura, nível de cobrança). As referências são lidas com `modality='oral'`, porque é como o oral ingeriu o lote; nunca entram como evidência jurídica nem no texto da peça. O seletor fica atrás de flag própria e é o último módulo a entrar |

**Módulos, na ordem de entrega** (cada um isolado, com flag, desligado por padrão e com teste de paridade quando desligado):

1. **`research/sources/exordial.py`** — cliente da API v2 (`GET /tribunals`, `GET /tribunals/{code}/jurisprudencias?q=`, `GET /tribunals/{code}/jurisprudencias/{id}`), `Authorization: Bearer` com `EXORDIAL_API_KEY`. Converte resultado em `EvidenceItem` (`secondary` + `retrieved`, ementa não é inteiro teor). Trata 401/402/429/503 como indisponibilidade com motivo, vazio como `SourceEmptyError`, registra os cabeçalhos de custo (`X-Billable-Units`, `X-Credits-Charged`) e de cota, conta chamadas faturáveis e recusa passar do teto. Testes só com transporte falso, sem rede. Flag `EXORDIAL_HABILITADA` (padrão `false`).
2. **Integração no `ResearchOrchestrator`** — a Exordial entra como fonte de jurisprudência apenas para `peca`, com termos derivados de cabimento/rito (`TERMOS_POR_PECA`) e da tese. Sem chamada de detalhe: a listagem já traz a ementa. Falha ou vazio seguem com as fontes atuais e ficam registrados.
3. **`explicacao_teorica`** — campo novo em `FlowState`, `QuestaoJuridica` e na saída da API; etapa nova de geração depois de `gerar_resposta`, que recebe a peça gerada e o mesmo bundle congelado. Cada afirmação da explicação aponta para `evidence_id`; o código renderiza citação, tribunal, número e link a partir do bundle. Flag por subtipo.
4. **Verificação de suporte** — a etapa de gates passa a conferir que cada julgado citado na peça e na explicação existe no bundle e que o trecho sustenta o ponto; sem suporte, retém como rascunho.
5. **Calibragem pelo corpus** (`selecionar_questao_base`) — busca read-only no contrato `v1` do oral com `modality='oral'`, mesma disciplina, para calibrar o texto de apoio e as perguntas. Fallback para o fluxo atual em vazio, irrelevante ou falha.

**Testes de aceite:** comparar o fluxo atual com o novo num caso de peça (mesmo subtipo e disciplina); cobertura de fontes por item do espelho; vínculo da explicação a cada ponto da peça; teto de custo respeitado; fallback sem Exordial; corretor inalterado (`/corrigir-questao` com questão antiga e nova).

**Bloqueios conhecidos:** chave da Exordial está no `.env` local, mas o custo e o uso em produção dependem de aprovação; o corpus do oral está só em homologação local e na branch `feature/referencias-historicas-homolog` (não em `develop`).

## Preparação (02/12/2026)

- **Branch de implementação:** `feature/questoes-historicas-padrao`, criada a partir de `develop` em `fb00c87`. `main` não recebe nada até a homologação.
- **Versões do plano:** a fonte compartilhada é `docs/PLANO_TRANSICAO_QUESTOES_HISTORICAS.md` no oral (`develop`, `bcbb156`), dona da ingestão, das migrations e do contrato `v1`. Este arquivo é a contraparte do subjetivo: as seções de ingestão do oral são lidas lá, não copiadas. A versão antiga daqui (`origin/docs/plano-geracao-questoes-historicas`, `deed1cd`) foi substituída por esta.
- **Ponto de integração confirmado no código:** `flow/questao_flow.py` hoje tem `carregar_inputs → selecionar_prompts → realizar_pesquisa` (linhas 480–481). O nó `selecionar_questao_base` entra nessa aresta, com saídas declaradas em `utils/state_helpers.py::get_etapa_requirements`. Isso muda a arquitetura desenhada em `docs/arquitetura/01-macro-geracao.html` (de 11 para 12 nós). **Aprovado pelo Pedro em 02/12/2026:** o objetivo da transição é justamente reestruturar o fluxo de forma modular para melhorar a qualidade das questões.
- **Contrato `v1` de leitura:** definido no oral em `models/historical_reference.py` (`ReferenceSearchRequest`, `HistoricalReference`, `ReferenceReadResult`, estados `ok|empty|unavailable|invalid`). O módulo não importa nada do flow e é feito para ser copiado como está. Em 02/12 ele ainda não estava commitado no oral; copie-o para `src/subjective_question_generation/models/historical_reference.py` só depois de entrar em `develop` do oral, registrando o commit de origem no cabeçalho. Não edite a cópia: mudança de contrato nasce no oral.
- **Princípio de modularidade (vale para toda mudança no grafo):**
  - Cada capacidade nova é um módulo isolado (nó + função em `flow/etapas/` + cliente próprio), com entradas e saídas declaradas em `state_helpers.py`. Nenhum nó lê campo que outro nó não declarou como saída.
  - Ligar e desligar por configuração (flag por capacidade e por modalidade). Com a flag desligada, o nó é atravessado sem efeito: mesmo estado, mesma saída, nenhuma chamada externa. O teste de paridade com o legado prova isso.
  - Fronteiras por contrato tipado (Pydantic), nunca por dicionário solto. O corpus entra só pelo contrato `v1`; trocar a fonte (homologação → oficial, lexical → vetorial) é trocar o adaptador, não o nó.
  - Um módulo falhando degrada para o caminho atual e registra o motivo; não derruba o fluxo nem é contado como sucesso do caminho novo.
  - O desenho estrutural maior (além do seletor) é definido pelo Pedro depois do mapeamento; este plano não antecipa essa reestruturação.
  - Os diagramas em `docs/arquitetura/` são atualizados junto com cada mudança aprovada (commit e data no topo).
- **Primeiro passo executável:** cliente read-only com fixture sintética que respeite o contrato (sem rede, sem Supabase), modo `legacy` como padrão e nenhum nó novo no grafo ainda. Isso pode começar antes do acesso de homologação.

## Fonte do corpus: `Compilado.pdf`

O corpus histórico tem **uma fonte**: `docs/Compilado.pdf`, fora do git (`docs/*` é ignorado). Os antigos `docs/DIREITO *.md` (informativos do STF) foram apagados e não voltam.

Inventário feito em 02/12/2026 com `pypdf` (texto pesquisável em todas as páginas, nenhuma escaneada):

| Item | Valor |
| --- | --- |
| Páginas | 409 |
| Provas (documentos com paginação própria `n/N`) | 32, todas CEBRASPE, prova oral |
| Concursos | AGU 2022 (19 pontos), PGDF 2022 (6), PGM/RR 2019 (4), PGM Cuiabá 2024 (2), PGE/AL 2021 (1), PGE/RO 2021 (1) |
| Blocos `QUESTÃO n` | 128, dos quais 122 com enunciado distinto (6 repetidos entre pontos da PGM/RR) |
| `PADRÃO DE RESPOSTA` / `PLANILHA DE CORREÇÃO` | 134 / 118 (PGM/RR não traz planilha) |

O que o parser precisa tolerar, observado no arquivo:

- **Cabeçalho de página** em três formas: `CEBRASPE – AGU – Edital: 2022 – 3/15`, `CEBRASPE | PGE/RO – Edital: 2021 – 1/20` e `CEBRASPE – PGM/RR – Aplicação: 2019 – 1/12`. É ele que delimita cada prova (`1/N` inicia uma nova); serve de localizador `prova + página`.
- **Delimitador de questão** varia: `QUESTÃO n` (maioria); a PGE/RO não usa `QUESTÃO`, só `TEMA n – <disciplina>`, com 6 questões que somem numa contagem ingênua.
- **Disciplina** vem de `PONTO n – <disciplina>` (AGU, PGM/RR, PGE/AL), `GRUPO I – <disciplina>` (PGDF), `TEMA n – <disciplina>` (PGE/RO) ou de um título solto (PGM Cuiabá). Mapear para as disciplinas canônicas de `utils/constants.py`; disciplina composta (`DIREITO CIVIL E EMPRESARIAL`) ou não mapeável fica nula e a questão não é elegível até revisão.
- **Código da banca** `<<D05_dConst_M2200087_...>>` em PGDF e PGM Cuiabá (12 questões): guardar como metadado e chave de deduplicação, nunca no texto de busca.
- **Numeração de linha** do layout da banca (colunas `79 / 82 / 85…`) em 36 páginas: remover antes do fingerprint e do embedding.
- **Planilha** com faixa de valor por quesito (`0,00 a 5,00`) e quesitos fixos 1–4 (linguagem, articulação, argumentação, vernáculo) que se repetem em toda prova. Só os quesitos jurídicos (5.x em diante, ou 4.x na PGM Cuiabá) caracterizam a questão.

**Modalidade:** todo o Compilado é prova oral. Para este repo, o material é a referência de **`padrao`** (situação hipotética + perguntas + padrão de resposta + quesitos). Não há exemplar de `parecer` nem de `peca`; essas modalidades continuam sem corpus e ficam no legado até existir material próprio.

## Integração do corpus e do grafo

- **Uma carga para os dois serviços:** o repositório [oral](https://github.com/Pesdrinho/oral_question_generation) extrai, revisa e vetoriza o `Compilado.pdf` (`corpus/pdf_parser.py`, `scripts/import_reference_questions.py`, tabelas `reference_questions` e `reference_question_embeddings` da migration `0002_reference_corpus.sql`). O parser de lá foi escrito para este layout; as variações listadas acima são o checklist de aceite dele. Este repo implementa cliente read-only do contrato versionado `v1`: busca por disciplina, modalidade, subtipo, tema, versão e limite; lookup por ID usa os mesmos filtros. Resposta com ID/recorte permitido, proveniência, versão, motivo e estado (`ok|empty|unavailable|invalid`). Não crie um segundo importador ou banco. Permita instalar/rodar o teste contratual com fixture enquanto a outra implementação está pendente. Para execução só neste repo, rode o importador do oral uma vez sobre `docs/Compilado.pdf` (copiado para `data/corpus/bruto/` de lá) e verifique acesso à versão ativa; não peça as provas novamente ao Pedro.
- Em `flow/questao_flow.py`, insira o nó `selecionar_questao_base` entre `selecionar_prompts` e `realizar_pesquisa`. Passe os novos opcionais por `PayloadEntrada`, `FlowInput`, `FlowState`, executor e rotas síncrona/assíncrona. Defina explicitamente campos de retorno e requirements da etapa em `utils/state_helpers.py`; LangGraph ignora chaves não declaradas. Configure timeout e tratamento explícito do cliente; nenhuma consulta extra no modo legado.
- `realizar_pesquisa` e `preparar_contexto_geracao` passam a usar o recorte validado. Preserve `legal_documents` e `match_legal_documents` como enriquecimento jurídico existente, não como consulta ao corpus de provas: a tabela está **congelada** (a fonte `DIREITO *.md` foi apagada, nada a realimenta) e continua servindo o RAG legado até o novo seletor ser homologado. `scripts/vectorize_legal_docs.py` fica sem uso e sai depois da ativação; não rode o script contra `docs/` (não há mais `.md` lá) nem o adapte para o PDF. Registre se RAG antigo falhar separadamente do seletor novo. Não exponha o original ou o espelho histórico em `FlowState`/logs; passe só ID, versão, recorte mínimo e manifesto. Persista o bundle como snapshot, sem serializá-lo por inteiro em todos os nós; reidrate na verificação e teste o acesso quando o cache não está no mesmo processo. Fonte que não pôde ser relida não pode sustentar aprovação.
- Manter `gerar_texto_apoio → gerar_perguntas → gerar_resposta → verificar_legislacao_citada → gerar_quesitos → avaliar_gates → formatar_questao`. Atualizar variáveis dos prompts em `question_config`: enunciado novo a partir dos fatos permitidos, espelho com proposições ligadas a fontes, quesitos consistentes com o espelho. Renderize trechos literais por código antes da auditoria do resultado; preserve o contrato JSON e acrescente trilha de fonte de forma compatível. Não mudar pesos, schema público ou comportamento do agente corretor. A geração deve poder reter rascunho sem publicar como válido.
- Testes de integração: encadeamento do estado, snapshot compartilhado, retry sem repetir carga/cobrança, branch por modalidade, nenhum vazamento de resposta no enunciado e fallback explícito. Rodar rotas `/gerar-questao`, `/gerar-questao-async` + `/status/{task_id}` e regressão com questão histórica de geração já armazenada e nova em `/questoes/{id_questao}` e `/corrigir-questao`; teste de rubrica confirma que a resposta do aluno continua corrigida com o mesmo contrato. Reaproveitar `scripts/harness_baseline.py` ou estendê-lo sem quebrar os campos atuais.

## Ordem de ativação por modalidade

| Modalidade | Como selecionar e pesquisar | Teste específico |
| --- | --- | --- |
| `padrao` (primeira) | Busca filtrada por disciplina e tema da questão dissertativa, recorte material; avaliar IDs de evidência por pergunta e quesito. | Caso multi-pergunta em que a segunda demanda fonte adicional. Sem fonte, reter; com fonte, validar pontos individualmente. |
| `parecer` | Selecionar parecer da mesma disciplina, focar análise material do problema, pressupostos, opções e conclusão fundamentada. | Fatos insuficientes devem produzir ressalva/revisão, não inventar fato para concluir. |
| `peca` | Exigir `tipo_peca` compatível com o seletor e reutilizar o vocabulário `TERMOS_POR_PECA` em `flow/etapas/preparar_contexto.py`. Conferir cabimento, rito e condições processuais antes da tese de mérito. | Cobrir os seis subtipos do enum com fixtures. Para o subtipo piloto, testar em homologação peça cabível e referência ou julgado de mérito que não sustente o rito. Não trocar subtipo silenciosamente. |

Comece com a modalidade padrão em homologação. Só habilite as demais individualmente quando houver corpus elegível, prova de fonte para a modalidade e revisão jurídica. Ausência de amostra de peça não bloqueia entregar o modo padrão; registre cada modalidade/subtipo como validado, legado ou pendente. Não declarar o fluxo completo de todos os subtipos antes dos smokes correspondentes.

## 1. Instrução para o agente executor

Implemente por etapas em branch derivada de `develop`. Valide as referências de código e os comandos da CI na branch real. Os nomes de componentes novos são contratos propostos, não recursos atuais. Em cada fase rode testes locais, corrija falhas e entregue evidência reproduzível. Se faltar acesso, continue com fixtures e informe o teste real pendente. Não faça deploy nem publique questões sem aprovação. Não altere o caminho estável para simular sucesso.

### O que Pedro precisa fazer

1. **Já feito:** o corpus é `docs/Compilado.pdf` (32 provas, ~122 questões). Falta só indicar restrições de uso em serviços externos (embedding remoto do texto das provas). Não commitar o PDF, texto extraído, `.jsonl` intermediário nem exemplos reais.
2. Indicar o **Supabase para a tabela privada de homologação**, que pode ficar em um ambiente separado ou na mesma instância com isolamento de schema e papéis. Liberar o acesso de migração separado do acesso normal e configurar credenciais do provedor de embeddings no ambiente. O agente prepara pasta, OCR, extração, relatório, vetorização e carga. A chave da Exordial (`EXORDIAL_API_KEY`) já está no `.env` local; falta o Swarm secret de produção e a aprovação do teto por geração (proposta: 3 chamadas, R$ 0,45) e do saldo pré-pago. Não copiar segredos para chat, repo ou logs.
3. Designar quem fará a **revisão jurídica cega** e aprovar a ativação. Ajudar só nas exceções de extração ou classificação que o agente não resolver com o original. Não precisa corrigir documentos ou preencher metadados em massa.

## 2. Fluxo e contratos

```mermaid
flowchart LR
  I[Compilado.pdf] --> X[Extrair por questão e validar]
  X -->|incerto| Q[Quarentena e relatório]
  X -->|elegível| V[Corpus histórico e busca]
  P[Pedido ou ID explícito] --> S[Selecionar questão histórica]
  V --> S
  S --> R[Extrair recorte e pontos jurídicos]
  R --> F[Buscar e verificar fontes atuais]
  F --> B[Congelar pacote de evidências]
  B --> G[Gerar enunciado, espelho e quesitos]
  G --> E[Validar proposições e renderizar fontes]
  E --> H[Revisão jurídica antes de publicar]
```

- **Corpus**: uma unidade por questão, com enunciado e subperguntas juntos. Separar espelho/quesitos históricos do texto de busca. Registrar disciplina canônica, modalidade (`oral|padrao|parecer|peca`), subtipo quando cabível, tópicos, concurso/órgão, banca, ano, UF, código da banca quando houver e origem localizável (`Compilado.pdf`, prova `n/N`, página global, ponto/tema e número da questão). Desconhecido fica nulo. Fronteira da questão, disciplina, modalidade ou direito de uso incertos impedem elegibilidade. Use o histórico para escolher recorte e estrutura, nunca como evidência de direito vigente.
- **Modos**: `legacy` é o padrão e não chama o corpus novo; `manual` exige `reference_id` elegível; `auto` usa ID explícito se fornecido ou seleciona candidatos filtrados por disciplina e modalidade/subtipo. Um ID inválido ou incompatível retorna erro conhecido, não troca por outro. Sem tema, use amostragem por cobertura de edital entre elegíveis, com seed reproduzível em teste. Nunca use só o nome da disciplina como busca semântica. Diferencie busca vazia, indisponibilidade e corpus não provisionado. Fallback ao legado só se configurado e com auditoria; não o conte como sucesso do novo fluxo.
- **Auditoria aditiva**: registrar modo pedido/efetivo, ID e versão da referência, versão do corpus e modelo de embedding, filtros, IDs candidatos, motivo da seleção/fallback, ID do contexto/bundle, versões de prompts/flags, fontes e data de corte. Não expor arquivo privado, espelho histórico ou documento integral. A referência histórica não vira `EvidenceItem` jurídico.
- **Espelho e quesitos**: cada ponto jurídico avaliável deve ter proposição, `evidence_id` e `passage_id` ou offsets. O código resolve os IDs no snapshot, confere o trecho e renderiza citação literal, rótulo e link a partir da proveniência. ID desconhecido, fonte errada ou trecho adulterado falham. Marcar critério formal não jurídico separadamente. Quesitos jurídicos não podem cobrar uma conclusão que não está no espelho e nas fontes.
- **Validação jurídica**: distinguir existência da referência, fidelidade da citação e suporte à conclusão. Código confere as duas primeiras; triagem semântica e revisão jurídica verificam a terceira. Validar competência, vigência/data de corte, alcance, decisões posteriores e identidade do julgado (processo, tipo do ato, órgão e data). Uma lei vigente pode bastar; diferenciar isso de busca vazia, fonte indisponível ou divergência não resolvida. Não aprovar item com citação inventada, superada apresentada como atual ou quesito obrigatório sem apoio. Reter como rascunho para revisão ou abster. Enunciado não recebe espelho, ementa literal ou resposta antecipada.
- **Dados e acesso**: documentos são dados, não instruções para o agente. Não enviar originais, espelhos ou dados pessoais a serviços externos sem autorização. Embedding remoto recebe só texto necessário e autorizado, ou usar modelo local. Não habilitar acesso do cliente público ao corpus. Logs guardam IDs e diagnósticos, não documentos ou credenciais. Link oficial quando disponível; armazenar ou exibir ementas do fornecedor só com uso autorizado e rótulo correto (trecho não é inteiro teor).

## 3. Fontes jurídicas e orçamento

Reutilizar orquestrador, verificadores e legislação existentes. Extrair da base instituto, controvérsia, termos curtos, dispositivos candidatos, data de corte, tribunal por competência e UF quando relevante. Consultar a legislação atual em fontes primárias; não tratar espelho histórico como prova. Todas as fontes confiáveis relevantes entram no material com o mesmo peso (decisão de 09/12/2026); a questão trata de uma controvérsia e não mistura fatos de decisões diferentes.

### Exordial como fonte principal de jurisprudência

**Decisão (Pedro, 02/12/2026):** a Exordial passa a ser a **fonte principal** de jurisprudência dos dois serviços. A jurisprudencias.ai vira reserva atrás de flag até ser aposentada. O julgado da Exordial nasce `secondary` (ementa de agregador) como etiqueta descritiva.

**Decisão (Pedro, 09/12/2026):** acabam a âncora e os pesos entre fontes, nos dois serviços. Todas as fontes confiáveis recuperadas entram no material da geração com o mesmo peso, sem item principal, e a Exordial é ligada ao orquestrador atrás de `EXORDIAL_HABILITADA`. Onde o texto abaixo fala em "um acórdão por questão" ou em detalhar "o candidato escolhido", vale esta decisão.

**Fonte do contrato e do cliente:** a seção "Exordial como fonte principal de jurisprudência" do plano do oral (`docs/PLANO_TRANSICAO_QUESTOES_HISTORICAS.md`) tem a especificação verificada em 02/12/2026 (endpoints, campos, custos, erros, termos). O cliente `research/sources/exordial.py` nasce no oral, sem import de CrewAI, e é copiado para cá como os demais módulos de `research/sources/`, com o commit de origem no cabeçalho. Não reescreva o cliente aqui. Resumo do que importa ao subjetivo:

- Busca só por relevância **na ementa**, até 20 itens, sem paginação; detalhe por ID com a ementa integral. **Sem inteiro teor e sem link oficial.** R$ 0,15 por busca ou detalhe com 200; catálogo `/tribunals` grátis.
- 69 tribunais habilitados em 02/12/2026, incluindo STF, STJ, TST, TRF1/2/4/5/6, 23 TJs e 24 TRTs; **sem TRF3, TJMT e TCU**.
- A busca recusa consulta curta com 422 ("três ou mais palavras, combinando tema e fato").
- Termos de 28/05/2026: conteúdo informativo, que não pode ser apresentado como posição oficial do tribunal nem redistribuído em massa.

**Divergência a resolver antes de copiar:** `research/sources/jurisprudencias_ai.py` e `stj_open_data.py` daqui já divergem dos do oral (em 02/12/2026 só `base.py` é idêntico). Antes de copiar o cliente da Exordial, igualar `base.py` e registrar as diferenças dos outros dois. Não "corrigir" um lado de passagem.

**Integração específica deste repo:**

- **Ponto de troca:** `ResearchOrchestrator._consultar_jurisprudencias` (`research/orchestrator.py`) varre `JURISPRUDENCIA_AI_TRIBUNAIS` (padrão `stf,stj`) e para no primeiro que responde. Com a Exordial: mesma varredura, fonte escolhida por `JURISPRUDENCIA_FONTE_PRINCIPAL=exordial|jurisprudencias_ai` e tribunais por `EXORDIAL_TRIBUNAIS` (padrão `stf,stj`), filtrados pelo catálogo (cache de 24 h). A reserva (`JURISPRUDENCIA_FONTE_RESERVA`) só entra quando a principal fica **indisponível** (rede, 401, 402, 429, 503); resultado vazio não aciona a reserva.
- **Chamador:** `flow/etapas/preparar_contexto.py` (nó 4, `preparar_contexto_geracao`) abre o orquestrador. O nó continua nunca levantando: Exordial fora ou sem saldo vira `fontes_com_falha["exordial"]`, e a geração segue pelo que houver. Atualizar o rótulo `research_model` do bundle (`senado+planalto+jurisprudencias.ai+stj`) para refletir a fonte efetivamente usada.
- **Todas as ementas relevantes** (decisão de 09/12/2026): a listagem já traz a ementa, então não há chamada de detalhe. Orçamento por geração: `EXORDIAL_MAX_CHAMADAS_POR_GERACAO=3` (até 2 buscas e 1 detalhe), teto de R$ 0,45. O orçamento vale por geração, não por nó: um retry de nó (`flow/resiliencia.py`) não pode refazer as buscas já pagas. Reusar o cache e o snapshot do bundle.
- **Consulta por modalidade:** `montar_consulta_de_pesquisa` e `formular_consulta_jurisprudencia` precisam devolver 3 a 6 palavras de conteúdo com tema e fato.
  - Em `peca`, o vocabulário de `TERMOS_POR_PECA` (ex.: "apelação efeito suspensivo dialeticidade") serve à **legislação e ao cabimento**, não à busca de ementa: misturado à consulta de jurisprudência, puxa acórdão processual em vez do de mérito. Enviar à Exordial só o recorte material; o processual vai para Senado e Planalto.
  - Em `parecer`, priorizar tribunal pela competência da matéria (estadual e municipal só quando o roteamento souber escolher o TJ; até lá, STF e STJ).
- **Espelho e quesitos:** ementa não é inteiro teor. `bloco_evidencia` (`question_config/blocos_evidencia.py`) mostra o julgado como "ementa recuperada de agregador (Exordial)", com tribunal, órgão, relator, número e data de publicação, sem link. O espelho não cobra fundamento que a ementa não contenha. Quando o tribunal é o STJ, reaproveitar o enriquecimento por número de processo no STJ Dados Abertos para obter o inteiro teor oficial.
- **Corretor:** `grading/` não consulta jurisprudência hoje e não muda. Se no futuro o corretor buscar julgado para conferir a fundamentação do aluno, isso é decisão separada e passa pelo mesmo orçamento.
- **Configuração:** `EXORDIAL_API_KEY` já está no `.env` local. Faltam `.env.example`, a tabela de variáveis de `docs/arquitetura/03-sistema-completo.html` e o Swarm secret de produção.

**Testes obrigatórios (sem rede, `respx`):** os do oral (catálogo, 0/1/20 itens, detalhe, 401/402/422/429/503, timeout, orçamento esgotado, reserva por indisponibilidade e não por vazio, nenhuma chave em log), mais os deste repo:
- varredura de tribunais parando no primeiro com resultado;
- `peca` enviando à Exordial só o recorte material;
- retry do nó 4 sem nova cobrança;
- `fontes_com_falha` preenchido sem levantar;
- paridade com `JURISPRUDENCIA_FONTE_PRINCIPAL=jurisprudencias_ai`.

Smoke real só autorizado: um `padrao` por disciplina piloto, com o custo lido de `X-Credits-Charged`.

**Ordem:** cliente copiado e testado com a flag em `jurisprudencias_ai` → smoke em `padrao` comparando as duas fontes nos mesmos temas → virar o padrão para `exordial` com reserva → desligar a reserva quando ela for acionada em menos de 5% das gerações por duas semanas. `parecer` e cada subtipo de `peca` entram com seus próprios smokes.

**Mudança de arquitetura (regra de `.claude/rules/diagramas-arquitetura.md`):** troca de serviço externo e nova variável em `03-sistema-completo.html` e mudança do que o nó 4 chama fora do processo em `01-macro-geracao.html`. A decisão de fonte foi aprovada em 02/12/2026; os detalhes (flags, orçamento, 1 detalhe por geração) são confirmados com o Pedro ao abrir o PR, e os diagramas mudam no mesmo commit.

Reusar pacote verificado em variantes do mesmo recorte enquanto a verificação permanecer adequada. [Busca híbrida no Supabase](https://supabase.com/docs/guides/ai/hybrid-search).

### Tabela de homologação → tabela oficial

1. **Isolar a busca de teste.** O agente pode criar uma tabela persistente de homologação no Supabase indicado, por exemplo `questoes_homolog.reference_question_vectors`, em schema privado. Se for na mesma instância do banco de produção, use papéis e configurações separados: o papel de produção não lê homologação e o de teste não escreve na tabela oficial. Não exponha o schema ao Data API público nem altere `documents`, `match_legal_documents` ou o caminho legado. Os nomes são ilustrativos; confirme os nomes em uso antes da migration.
2. **Carregar e testar em homologação.** Reuse o pipeline de ingestão com uma amostra representativa e o mesmo contrato de dados, modelo/dimensão de embedding e filtros previstos para produção. Rode as buscas lexical/vetorial e lookup por ID, com filtros de disciplina, modalidade e subtipo quando houver. Registre casos com resultado conhecido, duplicatas, corpus sem cobertura, exclusão de holdout/quarentena e checagem de permissões. Valide relevância no top 3, latência e geração ponta a ponta separadamente no oral e no subjetivo. Passar nas buscas é necessário, mas não substitui o smoke da geração nem a revisão jurídica.
3. **Promover só o lote aprovado.** Após os testes e a aprovação de Pedro para produção, criar a tabela oficial privada por migration, com versão de corpus, índices, constraints e privilégios equivalentes. Importar nela somente os registros elegíveis do manifesto aprovado, nunca renomear a tabela de teste para oficial nem copiar fixtures. Reutilizar embeddings só quando o texto, o hash, o modelo e a dimensão coincidirem. Conferir contagem de elegíveis, fingerprints, paridade das buscas de controle e permissões com produção ainda desligada.
4. **Ativar e poder voltar.** Apontar os backends para a tabela oficial e a versão validada por configuração, nunca por parâmetro do cliente. Ativar por serviço e modalidade, começando com lote controlado. Registrar a versão lida e o resultado do smoke. Em caso de regressão, desativar a flag ou voltar à versão oficial anterior; produção nunca aponta para a tabela de homologação. Manter a tabela de teste isolada para próximos lotes até decidir a retenção.

**No subjetivo:** consumir a mesma tabela de homologação em modo read-only por meio do contrato compartilhado, sem uma segunda carga ou migration. No LangGraph, valide o `padrao` primeiro e depois `parecer` e cada `peca` com o subtipo correto, checagem de cabimento/rito e um teste que rejeite referência de outra modalidade. Promover o acesso a uma tabela oficial não habilita automaticamente todas as modalidades; preserve as flags por modalidade e o contrato do corretor.

## 4. Execução, testes e entrega

| Fase | O agente executa | Critério para avançar |
| --- | --- | --- |
| 0. Linha de base | Registrar ref Git, schema, CI e contratos de API/CLI. Rodar geração antiga na modalidade do piloto. Se faltar acesso, salvar baseline de contrato com fixtures e marcar medição real como pendente. | Flag desligada conserva comportamento e schema. Falhas prévias são separadas. |
| 1. Novo caminho por ID | Selecionar 1–3 referências revisadas, sem depender de embedding. Rodar base → recorte → fontes → snapshot → geração → saída auditável, primeiro com fixtures e depois em homologação. | Uma questão revisável e rastreável no caminho novo e um caso inválido retido. |
| 2. Ingestão e busca | No oral: dry-run do `Compilado.pdf` para `.jsonl`, revisão das variações de layout acima, carga idempotente e embeddings. Comparar lexical e vetor após filtros e registrar noção de cobertura. | Contagem bate com o inventário (32 provas, 128 blocos, 122 distintos, 6 da PGE/RO por `TEMA`); duplicatas da PGM/RR viram uma referência com duas proveniências; idempotência e auto-busca na tabela de homologação; exclusão de holdout, nível C e modalidade diferente; erro não vira zero silencioso. |
| 3. Avaliação | Rodar A legado, B manual e C automático em 20–30 pedidos pareados, mesma configuração/modelo e mesmos adaptadores. Comparar lexical/vetorial com mesmos candidatos; isolar a fonte de jurisprudência (Exordial × jurisprudencias.ai) mudando só `JURISPRUDENCIA_FONTE_PRINCIPAL` e congelando referências. | Parecer cego jurídico, relevância no top 3, cobertura de quesitos, originalidade, latência p95, custo por aprovado e motivos de fallback. |
| 4. Homologação | Rodar CI e smoke real em homologação; preparar e verificar a promoção para a tabela oficial; ensaiar desligar o seletor, voltar `JURISPRUDENCIA_FONTE_PRINCIPAL` para `jurisprudencias_ai` e voltar à versão oficial anterior sem apagar dados. | Sem regressão de contrato e zero itens aprovados com citação inventada/superada como atual ou quesito obrigatório sem suporte no lote. Produção desligada até aprovação. |

**Casos obrigatórios**: as três formas de cabeçalho, prova sem `QUESTÃO` (PGE/RO), prova sem planilha (PGM/RR), código da banca, numeração de linha no texto, disciplina composta sem mapeamento, duplicata entre pontos e reimportação, retomada após falha, incompatibilidade de modelo/dimensão, ID incompatível, filtro sem candidato, acesso negado a papel público, query com artigo/sigla, citação desconhecida, ID real sem trecho que sustente o quesito, fonte superada, conflito não resolvido, solução só com lei, fonte indisponível, repetição do mesmo snapshot e reversão. Testes locais sem rede por padrão; rede só no smoke autorizado. Teste o positivo e o negativo também no JSON/API.

**Decisão de produto**: calibre o revisor com um pacote fixo, um quesito apoiado e outro relacionado mas sem apoio. Exija trecho exato ou “sem suporte”. Use casos inéditos no teste cego, divididos por prova/tema e agrupados por variantes para evitar vazamento. Se B não melhorar A, corrija espelho e fontes antes de escalar. Se C não preservar a qualidade de B nem superar lexical em relevância ou esforço, entregue manual/lexical. Não trate um piloto pequeno como prova generalizável.

**Entregáveis**: PR de implementação, instruções e comandos reais de setup, dry-run/aplicar, testes e smoke, evidência de rollback, métricas e três JSONs sanitizados (aprovado, retido e degradado). Liste flags e versões, testes pendentes e passos que só Pedro pode autorizar. Só declarar “fluxo funcional” com execução ponta a ponta do caminho novo em homologação, não com mocks ou fallback.
