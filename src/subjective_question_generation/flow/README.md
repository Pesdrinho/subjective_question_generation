# 🔄 Novo Fluxo LangGraph Simplificado

## 📋 Visão Geral

Este documento descreve a nova implementação simplificada do fluxo de geração de questões jurídicas usando LangGraph puro, sem a complexidade do CrewAI Flow.

## 🎯 Objetivos Alcançados

- ✅ **Código Limpo**: Estrutura modular e fácil de manter
- ✅ **Separação de Responsabilidades**: Cada etapa em arquivo independente
- ✅ **Logging Eficiente**: Entrada/saída de cada etapa claramente logada
- ✅ **Manutenibilidade**: Sem complexidade desnecessária
- ✅ **Compatibilidade**: Mantém FlowInput e QuestaoJuridica
- ✅ **Nova Funcionalidade**: Etapa de pesquisa contextual

## 📁 Estrutura de Arquivos

```
flow/
├── etapas/
│   ├── __init__.py               # Exports das etapas
│   ├── carregar_inputs.py        # Carrega FlowInput → FlowState
│   ├── selecionar_prompts.py     # Seleção dinâmica de prompts
│   ├── realizar_pesquisa.py      # 🆕 Pesquisa contextual
│   ├── gerar_questoes.py         # Geração de texto apoio + perguntas
│   ├── gerar_resposta.py         # Geração de padrão de resposta
│   ├── gerar_quesitos.py         # Geração de quesitos variáveis
│   └── formatar_questao.py       # Formatação final → QuestaoJuridica
├── novo_questao_flow.py          # 🎯 Fluxo LangGraph limpo
├── teste_novo_fluxo.py           # Script de teste
└── README_NOVO_FLUXO.md          # Esta documentação
```

## 🔄 Fluxo de Execução

```mermaid
graph TD
    A[carregar_inputs] --> B[selecionar_prompts]
    B --> C[realizar_pesquisa]
    C --> D[gerar_questoes]
    D --> E[gerar_resposta]
    E --> F[gerar_quesitos]
    F --> G[formatar_questao]
    G --> H[QuestaoJuridica]
```

## 🛠️ Como Usar

### Uso Básico

```python
from schemas import FlowInput, TipoQuestao
from flow.novo_questao_flow import run_questao_flow

# Criar input
flow_input = FlowInput(
    disciplina="Direito Civil",
    tipo_questao=TipoQuestao.PADRAO,
    numero_perguntas=2
)

# Executar fluxo
questao = run_questao_flow(flow_input)
print(f"Questão gerada: {questao.id_questao}")
```

### Compatibilidade com API Existente

```python
from flow.novo_questao_flow import execute_questao_flow_legacy

# Usar com parâmetros individuais (compatível com API antiga)
questao = execute_questao_flow_legacy(
    disciplina="Direito Penal",
    tipo_questao="parecer",
    numero_perguntas=3
)
```

## 📊 Estrutura de Estado (FlowState)

O estado unificado que transita entre todas as etapas:

```python
FlowState = TypedDict('FlowState', {
    # Entrada
    'disciplina': str,
    'tipo_questao': TipoQuestao,
    'tipo_peca': Optional[TipoPeca],
    'numero_perguntas': int,
    'environment': str,
    
    # Prompts e pesquisa
    'prompts_selecionados': Dict[str, str],
    'contexto_pesquisa': str,
    'fontes_pesquisa': List[str],
    
    # Conteúdo gerado
    'texto_apoio': str,
    'tipo_texto_apoio': str,
    'perguntas': List[str],
    'padrao_resposta': str,
    'quesitos_variaveis': List[Dict[str, str]],
    
    # Metadados
    'current_step': str,
    'execution_id': str,
    'tempo_inicio': float,
    'messages': List[BaseMessage]
})
```

## 🆕 Principais Melhorias

### 1. **Etapa de Pesquisa Contextual**
- Pesquisa informações relevantes antes da geração
- Melhora a qualidade das questões e respostas
- Fontes contextuais para fundamentação

### 2. **Logging Detalhado**
- Entrada e saída de cada etapa claramente logada
- Rastreabilidade completa do fluxo
- Debugging facilitado

### 3. **Modularidade**
- Cada etapa é independente e testável
- Fácil adição/remoção de etapas
- Manutenção simplificada

### 4. **Código Limpo**
- Sem complexidade desnecessária
- Estrutura clara e intuitiva
- Sem recursos avançados do LangGraph (conforme solicitado)

## 🔧 Comparação: Antes vs Depois

### Antes (questao_flow.py)
- ❌ Mistura CrewAI Flow + LangGraph
- ❌ Complexidade desnecessária
- ❌ Difícil de debugar
- ❌ Código espalhado

### Depois (novo_questao_flow.py)
- ✅ LangGraph puro e simples
- ✅ Código limpo e organizado
- ✅ Fácil de debugar e manter
- ✅ Etapas modulares

## 📝 Logs de Exemplo

```
11:30:15 | INFO | 🔄 Nó: carregar_inputs
11:30:15 | INFO | 🔄 ETAPA: Carregar Inputs
11:30:15 | INFO | ✅ ENTRADA:
11:30:15 | INFO |   📚 Disciplina: Direito Civil
11:30:15 | INFO |   📋 Tipo Questão: padrao
11:30:15 | INFO |   🔢 Número Perguntas: 2
11:30:15 | INFO | ✅ SAÍDA: Estado inicializado com dados de entrada

11:30:15 | INFO | 🔄 Nó: selecionar_prompts
11:30:15 | INFO | 🔄 ETAPA: Selecionar Prompts
11:30:15 | INFO | ✅ ENTRADA:
11:30:15 | INFO |   📋 Tipo Questão: padrao
11:30:15 | INFO | ✅ SAÍDA: Prompts selecionados:
11:30:15 | INFO |   🔑 question_crew_prompt: Você é um especialista em elaboração de questões jurídicas...
```

## 🧪 Testando

Execute o teste de integração:

```bash
cd src/subjective_question_generation/flow
python teste_novo_fluxo.py
```

## 🚀 Próximos Passos

1. **Testes Unitários**: Criar testes para cada etapa
2. **Integração com API**: Atualizar endpoints para usar novo fluxo
3. **Monitoramento**: Adicionar métricas de performance
4. **Recursos Avançados**: Implementar features avançadas do LangGraph gradualmente

## 📞 Suporte

Para dúvidas ou problemas com o novo fluxo:
1. Verifique os logs detalhados
2. Execute o teste de integração
3. Consulte esta documentação
4. Analise o código das etapas individuais 