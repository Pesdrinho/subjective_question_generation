"""
Etapa: Gerar a explicação do espelho (só peça e parecer).

Lê o padrão de resposta já gerado e escreve, para o candidato, a explicação
ponto a ponto de cada parte da peça ou do parecer, em texto puro: a plataforma
exibe o campo como está, então qualquer marcação Markdown que o modelo ainda
escreva é removida por `_limpar_explicacao`.

## Grounding em duas camadas

1. **Pré-carregado, sem custo de rede:** o mesmo `bloco_evidencia` do padrão de
   resposta — material pesquisado congelado + legislação já verificada pelo nó
   `verificar_legislacao_citada` (vigência no Senado, texto no Planalto). Por
   isso este nó roda DEPOIS da verificação.
2. **Complemento sob demanda:** duas ferramentas que o modelo pode chamar num
   laço com teto fixo — texto oficial de dispositivo (`consultar_legislacao`) e
   busca na base vetorial da disciplina. O teto existe porque o custo e o tempo
   de um laço sem limite não são previsíveis; esgotado o orçamento, o modelo é
   obrigado a escrever com o que já tem.

Jurisprudência não tem ferramenta de propósito: ela só entra se estiver no
material congelado, que é a única fonte verificada de julgados.

## Falha

A chamada de LLM levanta, e a política de repetição do nó cuida do erro
transitório — como nos demais nós gerativos. Falha de FERRAMENTA nunca levanta:
volta ao modelo como texto, e ele cita o dispositivo só pela identificação.
"""

from __future__ import annotations

import asyncio
import os
import re

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.tools import StructuredTool
from loguru import logger

from ...models.schemas import FlowState, TipoQuestao
from ...question_config.blocos_evidencia import bloco_para_prompt
from ...question_config.explicacao_espelho import (
    INSTRUCAO_FECHAMENTO,
    NOME_FERRAMENTA_BASE,
    NOME_FERRAMENTA_LEI,
    montar_prompt_explicacao,
)
from ...research.legislacao import consultar_legislacao, formatar_norma
from ...research.sources.planalto import PlanaltoClient
from ...research.sources.senado_legis import SenadoLegisClient
from ...utils.llms import gemini_flash
from ...utils.uso_tokens import ainvocar_com_medicao

ETAPA = "gerar_explicacao_espelho"

# Modalidades que recebem a explicação. Na questão padrão o espelho já é curto
# e serve de explicação por si.
MODALIDADES_COM_EXPLICACAO = frozenset({TipoQuestao.PECA.value, TipoQuestao.PARECER.value})

# Orçamento do laço de ferramentas: rodadas de modelo e consultas no total.
MAX_RODADAS_FERRAMENTAS = int(os.getenv("EXPLICACAO_MAX_RODADAS", "4"))
MAX_CONSULTAS = int(os.getenv("EXPLICACAO_MAX_CONSULTAS", "8"))

# Teto do retorno de uma ferramenta: o contexto é do espelho, não da consulta.
MAX_CHARS_RETORNO_FERRAMENTA = 9000

# Resultados por busca na base vetorial.
RESULTADOS_BUSCA_BASE = 4

# Artigos por chamada da ferramenta de legislação. O modelo agrupa vários
# ("1009, 1010, 1012") numa chamada só; cada um vira uma consulta.
MAX_ARTIGOS_POR_CHAMADA = 4

# Apelidos de códigos que o modelo usa no lugar do número da lei. O resolvedor
# de citações só reconhece "Lei N/AAAA" e a Constituição; sem esta tradução, a
# consulta a "CPC, art. 1.009" voltava "norma não reconhecida".
_APELIDOS_CODIGOS = {
    "cpc": "Lei 13.105/2015",
    "codigo de processo civil": "Lei 13.105/2015",
    "novo cpc": "Lei 13.105/2015",
    "cc": "Lei 10.406/2002",
    "codigo civil": "Lei 10.406/2002",
    "cp": "Decreto-Lei 2.848/1940",
    "codigo penal": "Decreto-Lei 2.848/1940",
    "cpp": "Decreto-Lei 3.689/1941",
    "codigo de processo penal": "Decreto-Lei 3.689/1941",
    "ctn": "Lei 5.172/1966",
    "codigo tributario nacional": "Lei 5.172/1966",
    "cdc": "Lei 8.078/1990",
    "codigo de defesa do consumidor": "Lei 8.078/1990",
    "clt": "Decreto-Lei 5.452/1943",
    "eca": "Lei 8.069/1990",
    "lia": "Lei 8.429/1992",
    "lei de improbidade administrativa": "Lei 8.429/1992",
    "lrf": "Lei Complementar 101/2000",
    "lei de responsabilidade fiscal": "Lei Complementar 101/2000",
    "lindb": "Decreto-Lei 4.657/1942",
}


def _normalizar_referencia(referencia: str) -> str:
    """Troca apelido de código pelo número da lei; o resto passa intacto."""
    import unicodedata

    chave = unicodedata.normalize("NFKD", referencia or "")
    chave = "".join(c for c in chave if not unicodedata.combining(c))
    chave = " ".join(chave.lower().replace("/", " ").split())
    chave = chave.removesuffix(" 2015").removesuffix(" 2002").strip()
    return _APELIDOS_CODIGOS.get(chave, referencia)


def _separar_artigos(artigo: str) -> list[str]:
    """'1009, 1010 e 1012' -> ['1009', '1010', '1012']; vazio -> ['']."""
    partes = [p.strip() for p in re.split(r"[,;/]|\se\s", artigo or "") if p.strip()]
    return partes[:MAX_ARTIGOS_POR_CHAMADA] or [""]


def explicacao_habilitada() -> bool:
    """Interruptor de rollback (`EXPLICACAO_ESPELHO_HABILITADA`, padrão ligado)."""
    return os.getenv("EXPLICACAO_ESPELHO_HABILITADA", "true").strip().lower() != "false"


def precisa_de_explicacao(state: FlowState | dict) -> bool:
    """Decide se a questão recebe a explicação do espelho."""
    tipo = state.get("tipo_questao") if isinstance(state, dict) else state.tipo_questao
    valor = str(getattr(tipo, "value", tipo) or "")
    return explicacao_habilitada() and valor in MODALIDADES_COM_EXPLICACAO


def _texto_da_resposta(mensagem: BaseMessage) -> str:
    """
    Extrai o texto de uma resposta do modelo.

    Alguns provedores devolvem `content` como lista de blocos em vez de string.
    """
    conteudo = mensagem.content
    if isinstance(conteudo, str):
        return conteudo
    partes = []
    for bloco in conteudo or []:
        if isinstance(bloco, str):
            partes.append(bloco)
        elif isinstance(bloco, dict) and bloco.get("type") == "text":
            partes.append(bloco.get("text", ""))
    return "".join(partes)


# Títulos das seções da explicação, na forma em que devem sair (texto puro).
TITULOS_SECOES = (
    "VISÃO GERAL",
    "EXPLICAÇÃO PONTO A PONTO",
    "CORRESPONDÊNCIA COM O ENUNCIADO",
    "FONTES UTILIZADAS",
)
_TITULO_POR_CHAVE = {t.casefold(): t for t in TITULOS_SECOES}

# Resquícios de Markdown, do mais estrutural (linha inteira) ao mais local.
# Todos exigem a marcação completa: asterisco solto ("R$ 1.000*"), sublinhado
# de campo a preencher ("____") e numeração "1." no início da linha passam.
_RE_CERCA_CODIGO = re.compile(r"^\s*(```|~~~)")
_RE_REGUA = re.compile(r"^\s*(?:(?:-\s*){3,}|(?:\*\s*){3,}|(?:_\s*){3,})$")
_RE_SEPARADOR_TABELA = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")
_RE_LINHA_TABELA = re.compile(r"^\s*\|(.*\|.*)\|\s*$")
_RE_CABECALHO = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")
_RE_CITACAO = re.compile(r"^\s*(?:>\s?)+")
_RE_MARCADOR = re.compile(r"^\s*[-*]\s+")
_RE_LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]+)\)")
_RE_NEGRITO_AST = re.compile(r"\*\*(?=\S)(.+?)(?<=\S)\*\*")
_RE_NEGRITO_SUB = re.compile(r"(?<!_)__(?=[^\s_])(.+?)(?<=[^\s_])__(?!_)")
_RE_ITALICO_AST = re.compile(r"(?<![\w*])\*(?=[^\s*])([^*\n]+?)(?<=[^\s*])\*(?![\w*])")
_RE_ITALICO_SUB = re.compile(r"(?<![\w_])_(?=[^\s_])([^_\n]+?)(?<=[^\s_])_(?![\w_])")
_RE_CODIGO = re.compile(r"`+([^`\n]*)`+")


def _link_para_texto(m: re.Match) -> str:
    rotulo, url = m.group(1).strip(), m.group(2)
    return url if rotulo == url else f"{rotulo} ({url})"


def _limpar_linha(linha: str) -> str | None:
    """Tira a marcação de uma linha; `None` descarta a linha inteira."""
    if _RE_CERCA_CODIGO.match(linha) or _RE_REGUA.match(linha):
        return None
    if _RE_SEPARADOR_TABELA.match(linha) and "|" in linha:
        return None
    tabela = _RE_LINHA_TABELA.match(linha)
    if tabela:
        celulas = [c.strip() for c in tabela.group(1).split("|")]
        linha = "; ".join(c for c in celulas if c)

    cabecalho = _RE_CABECALHO.match(linha)
    if cabecalho:
        linha = cabecalho.group(1)
    linha = _RE_CITACAO.sub("", linha)
    linha = _RE_MARCADOR.sub("", linha)

    linha = _RE_LINK.sub(_link_para_texto, linha)
    linha = _RE_NEGRITO_AST.sub(r"\1", linha)
    linha = _RE_NEGRITO_SUB.sub(r"\1", linha)
    linha = _RE_ITALICO_AST.sub(r"\1", linha)
    linha = _RE_ITALICO_SUB.sub(r"\1", linha)
    linha = _RE_CODIGO.sub(r"\1", linha)
    # Negrito sem par: "**" não tem uso em texto jurídico.
    linha = re.sub(r"\*{2,}", "", linha).rstrip()

    # Título de seção escrito em outra caixa ("## Visão geral", "**Visão geral:**")
    # volta à forma canônica, em maiúsculas.
    chave = linha.strip().rstrip(":").strip().casefold()
    return _TITULO_POR_CHAVE.get(chave, linha)


def _remover_markdown(texto: str) -> str:
    """
    Remove resquícios de Markdown que o modelo escreva apesar do prompt.

    Conservadora: só tira marcação completa e reconhecível, sem mexer no texto
    que ela envolve. A plataforma exibe a explicação como está.
    """
    linhas = [_limpar_linha(linha) for linha in texto.splitlines()]
    texto = "\n".join(linha for linha in linhas if linha is not None)
    # Linhas descartadas podem deixar vãos: no máximo uma linha em branco.
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def _limpar_explicacao(texto: str) -> str:
    """Remove resquícios de Markdown e descarta preâmbulo antes da primeira seção."""
    texto = _remover_markdown(texto or "")
    # O título precisa ser a linha inteira: "visão geral" no meio de uma frase
    # não é seção.
    padrao = "|".join(re.escape(t) for t in TITULOS_SECOES)
    secao = re.search(rf"(?m)^(?:{padrao})$", texto)
    return texto[secao.start() :].strip() if secao and secao.start() > 0 else texto


def _truncar(texto: str) -> str:
    if len(texto) <= MAX_CHARS_RETORNO_FERRAMENTA:
        return texto
    return texto[:MAX_CHARS_RETORNO_FERRAMENTA] + "\n[... retorno truncado ...]"


def _criar_ferramentas(
    senado: SenadoLegisClient,
    planalto: PlanaltoClient,
    disciplina: str,
) -> list[StructuredTool]:
    """
    Ferramentas ligadas aos clientes abertos desta execução.

    Um par de clientes para o laço inteiro: o circuit breaker acumula histórico
    entre as consultas, e o cache em disco evita repetir requisição.
    """

    async def consultar_legislacao_oficial(referencia: str, artigo: str = "") -> str:
        """Vigência (Senado) e texto consolidado oficial (Planalto) de uma norma federal.

        Args:
            referencia: identificação da norma, ex.: "Lei 8.429/1992", "CF/88", "Lei 13.105/2015".
            artigo: número do artigo, ex.: "10" ou "1009, 1010" (até 4). Vazio para a norma inteira.
        """
        norma = _normalizar_referencia(referencia)
        blocos = []
        for numero in _separar_artigos(artigo):
            try:
                dados = await consultar_legislacao(senado, planalto, norma, numero)
                blocos.append(formatar_norma(dados))
            except Exception as e:
                rotulo = f"{referencia}, art. {numero}" if numero else referencia
                blocos.append(
                    f"Não foi possível identificar ou consultar '{rotulo}' ({type(e).__name__}). "
                    "Cite o dispositivo apenas pela identificação, sem transcrever redação."
                )
        return _truncar("\n\n".join(blocos))

    async def buscar_base_juridica(consulta: str) -> str:
        """Busca semântica na base jurídica curada da disciplina (doutrina e resumos de julgados).

        Args:
            consulta: o conceito ou a controvérsia a aprofundar, em linguagem natural.
        """
        try:
            from ...tools.supabase_vector_tool import (
                METADATA_DISCIPLINE_KEY,
                SupabaseVectorTool,
                normalizar_disciplina,
            )

            ferramenta = SupabaseVectorTool(match_count=RESULTADOS_BUSCA_BASE)
            filtro = {METADATA_DISCIPLINE_KEY: normalizar_disciplina(disciplina)}
            # A ferramenta é síncrona (cliente Supabase + embedding HTTP).
            resultado = await asyncio.to_thread(ferramenta._run, consulta, filter_metadata=filtro)
        except Exception as e:
            return f"Busca na base indisponível ({type(e).__name__}). Siga sem este complemento."
        return _truncar(resultado or "Nenhum resultado na base para esta consulta.")

    return [
        StructuredTool.from_function(
            coroutine=consultar_legislacao_oficial, name=NOME_FERRAMENTA_LEI
        ),
        StructuredTool.from_function(coroutine=buscar_base_juridica, name=NOME_FERRAMENTA_BASE),
    ]


async def _laco_com_ferramentas(
    prompt: str, ferramentas: list[StructuredTool], log_results: bool
) -> tuple[str, list[str]]:
    """
    Conversa com o modelo até ele escrever a explicação ou o orçamento acabar.

    Devolve o texto final e a lista das consultas feitas (para o log).
    """
    por_nome = {f.name: f for f in ferramentas}
    modelo = getattr(gemini_flash, "model_name", None)
    com_ferramentas = gemini_flash.bind_tools(ferramentas)
    # Fechamento: as ferramentas continuam declaradas (o histórico tem chamadas
    # a elas), mas o modelo fica proibido de chamá-las.
    sem_ferramentas = gemini_flash.bind_tools(ferramentas, tool_choice="none")

    mensagens: list[BaseMessage] = [HumanMessage(content=prompt)]
    consultas: list[str] = []

    for rodada in range(1, MAX_RODADAS_FERRAMENTAS + 1):
        resposta: AIMessage = await ainvocar_com_medicao(
            com_ferramentas, mensagens, f"{ETAPA}:rodada_{rodada}", modelo=modelo
        )
        mensagens.append(resposta)

        if not resposta.tool_calls:
            return _texto_da_resposta(resposta), consultas

        for chamada in resposta.tool_calls:
            argumentos = ", ".join(f"{k}={v!r}" for k, v in chamada["args"].items())
            descricao = f"{chamada['name']}({argumentos})"
            if len(consultas) >= MAX_CONSULTAS:
                retorno = "Limite de consultas atingido. Escreva com o que já tem."
            elif chamada["name"] not in por_nome:
                retorno = f"Ferramenta desconhecida: {chamada['name']}."
            else:
                consultas.append(descricao)
                if log_results:
                    logger.info(f"   🔧 {descricao}")
                try:
                    retorno = await por_nome[chamada["name"]].ainvoke(chamada["args"])
                except Exception as e:
                    # Argumento fora do schema (ex.: `artigo` como número) é
                    # validado antes da corrotina e escaparia do try interno.
                    # Volta ao modelo como texto: falha de ferramenta não
                    # derruba a geração.
                    retorno = (
                        f"Erro ao chamar {chamada['name']} ({type(e).__name__}). "
                        "Use argumentos em texto, ex.: referencia='Lei 13.105/2015', artigo='1009'."
                    )
            mensagens.append(ToolMessage(content=str(retorno), tool_call_id=chamada["id"]))

        if len(consultas) >= MAX_CONSULTAS:
            break

    # Orçamento esgotado com o modelo ainda pedindo ferramenta.
    mensagens.append(HumanMessage(content=INSTRUCAO_FECHAMENTO))
    final = await ainvocar_com_medicao(
        sem_ferramentas, mensagens, f"{ETAPA}:fechamento", modelo=modelo
    )
    return _texto_da_resposta(final), consultas


async def gerar_explicacao_espelho(state: FlowState, log_results: bool = True) -> None:
    """
    Gera `state.explicacao_espelho` para peça e parecer.

    Para as demais modalidades (ou com o interruptor desligado) não faz nada:
    o grafo nem chega aqui, mas a guarda torna a etapa segura isoladamente.
    """
    if log_results:
        logger.info("🔄 ETAPA: Gerar Explicação do Espelho")

    if not precisa_de_explicacao(state):
        logger.info("⏭️ Explicação do espelho não se aplica a esta questão")
        return

    if not (state.padrao_resposta or "").strip():
        raise ValueError("Explicação do espelho exige padrão de resposta")

    prompt = montar_prompt_explicacao(
        tipo_questao=state.tipo_questao,
        tipo_peca=state.tipo_peca,
        disciplina=state.disciplina,
        texto_apoio=state.texto_apoio or "",
        perguntas=state.perguntas or [],
        padrao_resposta=state.padrao_resposta,
        # O mesmo bloco do espelho: material congelado + legislação verificada
        # + regras de citação.
        bloco_evidencia=bloco_para_prompt("padrao_resposta", state),
    )

    async with SenadoLegisClient() as senado, PlanaltoClient() as planalto:
        ferramentas = _criar_ferramentas(senado, planalto, state.disciplina)
        texto, consultas = await _laco_com_ferramentas(prompt, ferramentas, log_results)

    explicacao = _limpar_explicacao(texto)
    if not explicacao:
        # A marca "resposta vazia" é classificada como transitória pela política
        # de repetição do nó.
        raise ValueError("resposta vazia na explicação do espelho")

    state.explicacao_espelho = explicacao
    state.current_step = "mirror_explained"

    if log_results:
        logger.info(
            f"✅ Explicação do espelho: {len(explicacao)} chars, "
            f"{len(explicacao.split())} palavras, {len(consultas)} consulta(s) a ferramentas"
        )
