# Sistema de Geração de Questões Jurídicas para Concursos

Um sistema de IA baseado em CrewAI para geração automática de questões jurídicas para provas orais de concursos públicos.

## Funcionalidades

- Geração de questões jurídicas para 14 disciplinas do Direito
- Produção automática de padrões de resposta
- Formatação em JSON padronizado
- API REST para integração com outros sistemas
- Interface de linha de comando para uso interativo
- Suporte a execução como módulo Python

## Requisitos

- Python 3.9+
- Docker (opcional, para execução conteinerizada)
- Chaves de API para:
  - OpenRouter
  - Google AI (Gemini)
  - DeepSeek AI

## Instalação

1. Clone o repositório:
```bash
git clone https://github.com/seu-usuario/subjective_question_generation.git
cd subjective_question_generation
```

2. Configure o ambiente virtual e instale as dependências:
```bash
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou
.venv\Scripts\activate  # Windows

pip install -e .
```

3. Configure as variáveis de ambiente:
```bash
cp .env.example .env
# Edite o arquivo .env com suas chaves de API
```

## Uso

### Modo interativo via linha de comando

```bash
python -m subjective_question_generation.run interativo
```

### API REST

```bash
python -m subjective_question_generation.run api
```

A API estará disponível em http://localhost:8000.

### Como módulo Python

```python
from subjective_question_generation import FlowInput, run_flow

# Criar objeto de entrada
input_data = FlowInput(disciplina="Direito Constitucional")

# Executar o fluxo
resultado = run_flow(input_data)

# Acessar o resultado
print(f"Status: {resultado.status}")
print(f"Arquivo salvo: {resultado.arquivo_salvo}")
```

## Correção de respostas

`POST /corrigir-questao` (multipart) compara a resposta do aluno com o espelho da
questão gerada e devolve conceito, justificativa e apontamentos por quesito.

| Campo | Obrigatório | O que é |
|---|---|---|
| `id_questao` | sim | `id_questao` devolvido por `/gerar-questao` |
| `arquivo` | um dos dois | `.txt` (preferencial), `.pdf` ou `.docx` |
| `texto_resposta` | um dos dois | a resposta como texto puro |
| `questao_json` | não | JSON da questão, para questões que o servidor não indexou |
| `verificar_vigencia` | não (padrão `true`) | apura no Senado a vigência das normas citadas pelo aluno |

```bash
curl -X POST https://<host>/corrigir-questao \
  -F id_questao=questao_padrao_2a84e88ea4de_1787259162 \
  -F arquivo=@resposta.txt
```

Cada apontamento traz `linhas`, `trecho_resposta` (conferido contra o texto:
`trecho_verificado`), `trecho_espelho`, `descricao` e `como_corrigir`. A nota é
calculada por código a partir dos conceitos, com os pesos de
`question_config/pesos_correcao.yaml`; a régua ainda não foi calibrada contra um
corretor humano (`metadados.modo = "observacao"`).

Rotas de apoio: `/corrigir-questao-async` + `/correcoes/status/{task_id}`,
`/correcoes/{id_correcao}`, `/questoes` e `/questoes/{id_questao}`. O desenho
completo está em `docs/tranferencia-subjetivas/05-agente-avaliador.md`.

Variáveis opcionais: `LLM_MODEL_CORRECAO` (padrão `google/gemini-3-flash-preview`),
`CORRECAO_CONCORRENCIA` (4), `CORRECAO_VERIFICAR_VIGENCIA` (`true`),
`QUESTOES_DIR` (`outputs/questoes`) e `CORRECOES_DIR` (`outputs/correcoes`).

## Exemplos

O diretório `examples/` contém scripts de exemplo para usar o sistema:

- `exemplo_uso_direto.py`: Exemplo de uso como módulo Python
- `exemplo_api.py`: Exemplo de uso da API REST

## Estrutura do Projeto

```
subjective_question_generation/
├── Dockerfile
├── LICENSE
├── README.md
├── examples/
│   ├── exemplo_api.py
├── pyproject.toml
├── setup.py
└── src/
    └── subjective_question_generation/
        ├── __init__.py
        ├── api.py
        ├── constants.py
        ├── crews/
        │   ├── answer_crew/
        │   └── question_crew/
        ├── llms.py
        ├── main.py
        ├── models.py
        ├── run.py
        ├── tools/
        └── utils/
```

## Fluxo de Funcionamento

1. **QuestionCrew**: Gera a questão jurídica inicial
   - Professor: Elabora a questão
   - Especialista: Aprimora a questão
   - Revisor: Revisa tecnicamente

2. **AnswerCrew**: Cria o padrão de resposta
   - Pesquisador: Busca informações atualizadas
   - Especialista: Elabora fundamentação técnica
   - Professor: Produz resposta didática

3. **Formatação Determinística**: Formatação direta sem LLM (quesitos padronizados)
   - Formatador: Estrutura todos os componentes

## Disciplinas Suportadas

- Direito Constitucional
- Direito Administrativo
- Direito Civil
- Direito Processual Civil
- Direito Penal
- Direito Processual Penal
- Direito Tributário
- Direito Empresarial
- Direito do Trabalho
- Direito Ambiental
- Direito Internacional
- Direito Financeiro
- Direito Previdenciário
- Direito Eleitoral

## Licença

Este projeto está licenciado sob a licença MIT - veja o arquivo LICENSE para detalhes.
