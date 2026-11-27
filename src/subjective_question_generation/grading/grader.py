"""
Orquestração da correção de uma resposta contra o espelho da questão.

Fluxo (doc 05 §3, adaptado):

    montar_rubrica + conhecimento da modalidade         determinístico
            ↓
    sinais determinísticos + vigência das normas citadas   sem LLM
            ↓
    ┌ checklist dos quesitos fixos  (1 chamada)        ┐  em paralelo,
    └ um quesito específico por chamada (N chamadas)   ┘  com teto de concorrência
            ↓
    conferência dos trechos citados pelo corretor       determinístico
            ↓
    nota                                                aritmética, nunca LLM
            ↓
    devolutiva geral                                    LLM, DEPOIS dos conceitos

Por que não um StateGraph: o fluxo é um fan-out de chamadas independentes
seguido de agregação — não há ramificação nem estado compartilhado entre
etapas que justifique o grafo. O que o grafo daria (retry por nó) está aqui em
`_chamar_llm_json`, reaproveitando o mesmo classificador de erro transitório
da geração (`flow/resiliencia.py`).

Degradação: um quesito que falha depois das tentativas vira `falhou` e sai da
nota; a devolutiva que falha cai num resumo determinístico. A correção só
devolve `error` quando nenhum quesito pôde ser avaliado.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from loguru import logger
from pydantic import BaseModel, ValidationError

from ..flow.resiliencia import erro_transitorio
from ..models.schemas import QuestaoJuridica
from ..utils.citation_validator import extrair_citacoes_do_texto
from ..utils.llms import _LLMPreguicoso
from ..utils.uso_tokens import iniciar_medicao, invocar_com_medicao
from . import prompts as P
from .aggregation import calcular_nota
from .conhecimento import ConhecimentoModalidade, conhecimento_modalidade
from .extracao import localizar_trecho
from .models import (
    AvaliacaoQuesito,
    CitacaoAluno,
    OrigemQuesito,
    QuesitoRubrica,
    RespostaExtraida,
    ResultadoCorrecao,
    SaidaLLMChecklist,
    SaidaLLMFeedback,
    SaidaLLMQuesito,
    Sinalizacao,
    SituacaoQuesito,
    TipoApontamento,
)
from .rubrica import montar_rubrica

T = TypeVar("T", bound=BaseModel)

VERSAO_CORRETOR = "1.0.0"

# Gemini 3 Flash por padrão: é o modelo que já serve a geração em produção pelo
# mesmo OpenRouter, então a correção nasce sem credencial nova. Na F9.3 o
# gpt-5.1 citou com mais lastro, mas custa ~4×; a troca é uma variável de
# ambiente (`LLM_MODEL_CORRECAO`), sem editar código.
MODELO_PADRAO = "google/gemini-3-flash-preview"

TENTATIVAS_LLM = int(os.getenv("CORRECAO_TENTATIVAS_LLM", "3"))
CONCORRENCIA_LLM = int(os.getenv("CORRECAO_CONCORRENCIA", "4"))
TIMEOUT_VIGENCIA_S = float(os.getenv("CORRECAO_TIMEOUT_VIGENCIA_S", "15"))
LIMITE_NORMAS_VIGENCIA = 8

# Abaixo disso a resposta não sustenta correção de conteúdo. Ainda é corrigida
# — o aluno precisa do retorno —, mas sai sinalizada.
PALAVRAS_MINIMAS = 80

_llm_correcao: _LLMPreguicoso | None = None


def _llm() -> _LLMPreguicoso:
    """
    Modelo do corretor, criado no primeiro uso (mesma preguiça de `utils/llms.py`).

    Temperatura baixa porque correção é decisão, não criação — a mesma resposta
    deve receber o mesmo conceito. Não zero: o Gemini 3 degrada (repete texto)
    com temperatura muito baixa.

    `response_format=json_object` força JSON válido no provedor e elimina a
    classe de falha "o modelo respondeu com prosa antes do JSON". Desligável
    por ambiente para modelos roteados que não o suportam.
    """
    global _llm_correcao
    if _llm_correcao is None:
        kwargs: dict[str, Any] = {
            "model": MODELO_PADRAO,
            "temperature": float(os.getenv("LLM_TEMPERATURE_CORRECAO", "0.2")),
            "max_tokens": int(os.getenv("LLM_MAX_TOKENS_CORRECAO", "8192")),
            "request_timeout": 150,
        }
        if os.getenv("LLM_CORRECAO_JSON_MODE", "true").strip().lower() != "false":
            kwargs["model_kwargs"] = {"response_format": {"type": "json_object"}}
        _llm_correcao = _LLMPreguicoso(override_env="LLM_MODEL_CORRECAO", **kwargs)
    return _llm_correcao


def modelo_em_uso() -> str:
    return os.getenv("LLM_MODEL_CORRECAO", "").strip() or MODELO_PADRAO


# =========================================================================== #
#                           Chamada ao LLM com JSON                            #
# =========================================================================== #


class SaidaInvalida(Exception):
    """O modelo respondeu, mas não com o JSON pedido. Vale nova tentativa."""


def _extrair_json(texto: str) -> dict[str, Any]:
    """Tolera cerca de código e texto em volta do objeto."""
    bruto = (texto or "").strip()
    if bruto.startswith("```"):
        bruto = re.sub(r"^```[a-zA-Z]*\s*", "", bruto)
        bruto = re.sub(r"\s*```$", "", bruto)
    try:
        dados = json.loads(bruto)
    except json.JSONDecodeError:
        inicio, fim = bruto.find("{"), bruto.rfind("}")
        if inicio < 0 or fim <= inicio:
            raise SaidaInvalida("resposta sem objeto JSON") from None
        try:
            dados = json.loads(bruto[inicio : fim + 1])
        except json.JSONDecodeError as e:
            raise SaidaInvalida(f"JSON malformado: {e}") from None
    if isinstance(dados, list) and len(dados) == 1 and isinstance(dados[0], dict):
        dados = dados[0]
    if not isinstance(dados, dict):
        raise SaidaInvalida("JSON não é um objeto")
    return dados


async def _chamar_llm_json(prompt: str, esquema: type[T], etapa: str) -> T:
    """
    Invoca o modelo e valida a saída contra `esquema`, com novas tentativas.

    Tenta de novo em erro transitório do provedor (mesmo classificador da
    geração) e em saída inválida — JSON quebrado é falha de amostragem, não de
    pedido, e a segunda amostra costuma vir certa.
    """
    mensagens = [SystemMessage(content=P.SISTEMA_CORRETOR), HumanMessage(content=prompt)]
    ultimo_erro: Exception | None = None

    for tentativa in range(1, TENTATIVAS_LLM + 1):
        try:
            # `invocar_com_medicao` é síncrono; `to_thread` copia o contexto,
            # então o medidor de tokens desta correção continua visível.
            resposta = await asyncio.to_thread(invocar_com_medicao, _llm(), mensagens, etapa)
            conteudo = resposta.content
            if isinstance(conteudo, list):  # alguns provedores devolvem partes
                conteudo = "".join(
                    p.get("text", "") if isinstance(p, dict) else str(p) for p in conteudo
                )
            if not str(conteudo).strip():
                raise SaidaInvalida("empty response")
            dados = _normalizar_saida(_extrair_json(str(conteudo)))
            return esquema.model_validate(dados)
        except (SaidaInvalida, ValidationError) as e:
            ultimo_erro = e
            logger.warning(f"🔁 [{etapa}] saída inválida (tentativa {tentativa}): {str(e)[:300]}")
        except Exception as e:
            ultimo_erro = e
            if not erro_transitorio(e):
                raise
        if tentativa < TENTATIVAS_LLM:
            await asyncio.sleep(min(2**tentativa, 20))

    raise RuntimeError(f"{etapa}: falhou após {TENTATIVAS_LLM} tentativas — {ultimo_erro}")


# --------------------------------------------------------------------------- #
#        Normalização da saída: o modelo erra caixa e sinônimo de enum          #
# --------------------------------------------------------------------------- #

_TIPOS = {t.value for t in TipoApontamento}
_SINONIMOS_TIPO = {
    "fundamentacao": "fundamentacao_incorreta",
    "erro": "erro_juridico",
    "erro_de_direito": "erro_juridico",
    "ausencia": "omissao",
    "omissão": "omissao",
    "estrutural": "estrutura",
    "ponto_forte": "acerto",
    "acerto_parcial": "imprecisao",
}
_GRAVIDADES = {"critica", "relevante", "menor"}
_STATUS = {"presente", "parcial", "ausente", "incorreto"}
_CONFIANCAS = {"alta", "media", "baixa"}


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )


def _rotulo(valor: Any) -> str:
    return re.sub(r"[\s\-]+", "_", _sem_acento(str(valor or "")).strip().lower())


def _inteiros(valor: Any) -> list[int]:
    if valor is None:
        return []
    if not isinstance(valor, list):
        valor = [valor]
    saida: list[int] = []
    for v in valor:
        for n in re.findall(r"\d+", str(v)):
            saida.append(int(n))
    return saida


def _normalizar_apontamento(a: dict[str, Any]) -> dict[str, Any]:
    tipo = _rotulo(a.get("tipo"))
    tipo = _SINONIMOS_TIPO.get(tipo, tipo)
    gravidade = _rotulo(a.get("gravidade"))
    return {
        **a,
        "tipo": tipo if tipo in _TIPOS else "imprecisao",
        "gravidade": gravidade if gravidade in _GRAVIDADES else "relevante",
        "linhas": _inteiros(a.get("linhas")),
        "descricao": str(a.get("descricao") or "").strip() or "(sem descrição)",
        "como_corrigir": str(a.get("como_corrigir") or "").strip(),
        "trecho_resposta": (str(a["trecho_resposta"]).strip() or None)
        if a.get("trecho_resposta")
        else None,
        "trecho_espelho": (str(a["trecho_espelho"]).strip() or None)
        if a.get("trecho_espelho")
        else None,
        "trecho_verificado": None,  # só o código preenche
    }


def _normalizar_item(d: dict[str, Any]) -> dict[str, Any]:
    elementos = []
    for e in d.get("elementos_esperados") or []:
        if isinstance(e, dict):
            status = _rotulo(e.get("status"))
            elementos.append(
                {
                    **e,
                    "elemento": str(e.get("elemento") or "").strip() or "(elemento)",
                    "status": status if status in _STATUS else "parcial",
                    "linhas": _inteiros(e.get("linhas")),
                    "evidencia": (str(e["evidencia"]).strip() or None)
                    if e.get("evidencia")
                    else None,
                }
            )
    confianca = _rotulo(d.get("confianca"))
    conceito = d.get("conceito")
    if isinstance(conceito, str):
        numeros = _inteiros(conceito)
        conceito = numeros[0] if numeros else None
    elif isinstance(conceito, float):
        conceito = int(conceito)
    nao_aplica = d.get("nao_aplica")
    if isinstance(nao_aplica, str):
        nao_aplica = nao_aplica.strip().lower() in {"true", "sim", "1"}
    return {
        **d,
        "elementos_esperados": elementos,
        "justificativa": str(d.get("justificativa") or "").strip(),
        "apontamentos": [
            _normalizar_apontamento(a) for a in (d.get("apontamentos") or []) if isinstance(a, dict)
        ],
        "nao_aplica": bool(nao_aplica),
        "conceito": conceito,
        "confianca": confianca if confianca in _CONFIANCAS else "media",
    }


def _normalizar_saida(dados: dict[str, Any]) -> dict[str, Any]:
    if "itens" in dados and isinstance(dados["itens"], list):
        return {
            **dados,
            "itens": [
                {**_normalizar_item(i), "id": str(i.get("id") or "").strip().upper()}
                for i in dados["itens"]
                if isinstance(i, dict)
            ],
        }
    if "justificativa" in dados or "elementos_esperados" in dados:
        return _normalizar_item(dados)
    return dados


# =========================================================================== #
#                         Sinais determinísticos (sem LLM)                     #
# =========================================================================== #

_INDICADORES_EVASIVOS = (
    "não há informação específica",
    "não sei",
    "não tenho conhecimento",
    "não foi possível identificar",
    "não há informações disponíveis",
    "não é possível responder",
)


def _normalizar_busca(texto: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _sem_acento(texto).casefold())


def _linha_de(fragmento: str, linhas: list[str]) -> int | None:
    alvo = _normalizar_busca(fragmento)
    if not alvo:
        return None
    for i, linha in enumerate(linhas, start=1):
        if alvo in _normalizar_busca(linha):
            return i
    return None


def _shingles(texto: str, n: int = 8) -> set[str]:
    palavras = re.findall(r"\w+", _sem_acento(texto).casefold())
    return {" ".join(palavras[i : i + n]) for i in range(max(0, len(palavras) - n + 1))}


def _sinais_deterministicos(
    questao: QuestaoJuridica, resposta: RespostaExtraida
) -> list[Sinalizacao]:
    sinais: list[Sinalizacao] = []

    if resposta.total_palavras < PALAVRAS_MINIMAS:
        sinais.append(
            Sinalizacao(
                codigo="resposta_muito_curta",
                severidade="alta",
                detalhe=(
                    f"A resposta tem {resposta.total_palavras} palavras; uma resposta de "
                    "prova discursiva raramente se sustenta com menos de "
                    f"{PALAVRAS_MINIMAS}."
                ),
            )
        )

    texto_lower = resposta.texto.lower()
    evasivos = [i for i in _INDICADORES_EVASIVOS if i in texto_lower]
    if evasivos:
        sinais.append(
            Sinalizacao(
                codigo="resposta_evasiva",
                severidade="media",
                detalhe="Trechos de evasão: " + "; ".join(f'"{e}"' for e in evasivos),
            )
        )

    # Cópia do enunciado: fração dos 8-gramas da resposta que já estão no caso.
    # A FGV e a FCC zeram cópia do texto de apoio; aqui vira aviso.
    resposta_ng = _shingles(resposta.texto)
    if len(resposta_ng) >= 20:
        enunciado_ng = _shingles(" ".join([questao.texto_apoio, *questao.perguntas]))
        fracao = len(resposta_ng & enunciado_ng) / len(resposta_ng)
        if fracao >= 0.4:
            sinais.append(
                Sinalizacao(
                    codigo="copia_do_enunciado",
                    severidade="alta" if fracao >= 0.6 else "media",
                    detalhe=(
                        f"{fracao:.0%} da resposta reproduz literalmente o texto de apoio "
                        "ou o comando. Transcrição do enunciado não pontua."
                    ),
                )
            )

    for aviso in resposta.avisos:
        sinais.append(Sinalizacao(codigo="extracao", severidade="baixa", detalhe=aviso))

    return sinais


def _citacoes_aluno(questao: QuestaoJuridica, resposta: RespostaExtraida) -> list[CitacaoAluno]:
    espelho = _normalizar_busca(questao.padrao_resposta)
    citacoes: list[CitacaoAluno] = []
    for c in extrair_citacoes_do_texto(resposta.texto):
        citacoes.append(
            CitacaoAluno(
                tipo=c.tipo,
                texto=c.texto_original,
                linha=_linha_de(c.texto_original, resposta.linhas),
                presente_no_espelho=bool(_normalizar_busca(c.texto_original))
                and _normalizar_busca(c.texto_original) in espelho,
            )
        )
    return citacoes


async def _verificar_vigencia(
    resposta: RespostaExtraida, citacoes: list[CitacaoAluno]
) -> tuple[list[Sinalizacao], dict[str, dict[str, Any]]]:
    """
    Apura no Senado a vigência das normas que o ALUNO citou.

    Reaproveita os clientes da geração (`research/sources/senado_legis.py`).
    Só o Senado, sem o Planalto: aqui a pergunta é "ainda vale?", não "qual o
    texto?" — e cada fonte a menos é latência a menos na rota.

    Vira sinalização, nunca desconto automático: um falso positivo de apuração
    que derruba a nota de um aluno é incidente, não bug (doc 05 §3).
    """
    from ..research.sources.senado_legis import SenadoLegisClient, extrair_citacoes_de_norma
    from ..tools.exceptions import SourceEmptyError

    normas = [
        c
        for c in extrair_citacoes_de_norma(resposta.texto, limite=LIMITE_NORMAS_VIGENCIA)
        if c.identificavel
    ]
    if not normas:
        return [], {}

    sinais: list[Sinalizacao] = []
    apurado: dict[str, dict[str, Any]] = {}

    async def _uma(senado: Any, citacao: Any) -> None:
        rotulo = f"{citacao}" + (f", art. {citacao.artigo}" if citacao.artigo else "")
        try:
            norma = await senado.detalhar(citacao)
        except SourceEmptyError:
            apurado[rotulo] = {"norma_encontrada": False}
            sinais.append(
                Sinalizacao(
                    codigo="norma_nao_localizada",
                    severidade="media",
                    detalhe=(
                        f"{citacao} não foi localizada na base oficial do Senado — "
                        "confira número e ano."
                    ),
                    linhas=[n for n in [_linha_de(str(citacao.numero), resposta.linhas)] if n],
                )
            )
            return
        except Exception as e:
            apurado[rotulo] = {"erro": f"{type(e).__name__}"}
            return
        info: dict[str, Any] = {"norma_encontrada": True, "norma": norma.nome}
        if citacao.artigo:
            status = norma.status_do_artigo(str(citacao.artigo).lstrip("aArRtT. "))
            info.update({"situacao": status.situacao, "revogado": status.revogado})
            if status.revogado:
                sinais.append(
                    Sinalizacao(
                        codigo="dispositivo_revogado",
                        severidade="alta",
                        detalhe=(
                            f"{norma.nome}, art. {citacao.artigo}: {status.resumo()}. "
                            "Dispositivo revogado não pode servir de fundamento."
                        ),
                    )
                )
        apurado[rotulo] = info

    try:
        async with SenadoLegisClient() as senado:
            await asyncio.wait_for(
                asyncio.gather(*(_uma(senado, c) for c in normas)),
                timeout=TIMEOUT_VIGENCIA_S,
            )
    except TimeoutError:
        logger.warning(f"⏱️ Vigência das normas do aluno: tempo esgotado ({TIMEOUT_VIGENCIA_S}s)")
    except Exception as e:
        logger.warning(f"⚠️ Vigência das normas do aluno não apurada: {e}")

    # Liga a apuração às citações já extraídas, para o retorno mostrar tudo junto.
    for cit in citacoes:
        for rotulo, info in apurado.items():
            if "revogado" in info and _normalizar_busca(cit.texto) in _normalizar_busca(rotulo):
                cit.vigencia = info.get("situacao")
                cit.revogado = info.get("revogado")
    return sinais, apurado


def _bloco_vigencia(apurado: dict[str, dict[str, Any]]) -> str:
    """Resumo da apuração de vigência para o corretor — fato verificado, não opinião."""
    linhas = []
    for rotulo, info in apurado.items():
        if info.get("norma_encontrada") is False:
            linhas.append(f"- {rotulo}: NÃO LOCALIZADA na base oficial (provável citação errada)")
        elif info.get("revogado"):
            linhas.append(f"- {rotulo}: REVOGADO")
        elif info.get("situacao"):
            linhas.append(f"- {rotulo}: {info['situacao']}")
    if not linhas:
        return ""
    return (
        "\n=== VERIFICAÇÃO AUTOMÁTICA DAS NORMAS CITADAS PELO CANDIDATO (Senado Federal) ===\n"
        + "\n".join(linhas)
        + "\nDispositivo REVOGADO ou norma NÃO LOCALIZADA usados como fundamento são erro "
        "(fundamentacao_incorreta) no quesito em que aparecem.\n"
    )


# =========================================================================== #
#                         Avaliação dos quesitos (LLM)                         #
# =========================================================================== #


def _perguntas(questao: QuestaoJuridica) -> str:
    return "\n".join(f"{i}. {p}" for i, p in enumerate(questao.perguntas, start=1))


def _contexto_comum(
    questao: QuestaoJuridica,
    resposta: RespostaExtraida,
    conhecimento: ConhecimentoModalidade,
    bloco_vigencia: str,
) -> dict[str, str]:
    return {
        "metodo": P.METODO_CORRECAO,
        "formato_apontamento": P.FORMATO_APONTAMENTO,
        "rotulo": conhecimento.rotulo,
        "disciplina": questao.disciplina,
        "conhecimento": conhecimento.como_texto(),
        "texto_apoio": questao.texto_apoio,
        "perguntas": _perguntas(questao),
        "padrao_resposta": questao.padrao_resposta,
        "resposta_numerada": resposta.texto_numerado + bloco_vigencia,
    }


def _avaliacao_base(q: QuesitoRubrica, situacao: SituacaoQuesito, **extra: Any) -> AvaliacaoQuesito:
    return AvaliacaoQuesito(
        id=q.id,
        nome=q.nome,
        origem=q.origem,
        situacao=situacao,
        conceito_maximo=q.conceito_maximo,
        peso=q.peso,
        **extra,
    )


def _converter_saida(q: QuesitoRubrica, saida: SaidaLLMQuesito) -> AvaliacaoQuesito:
    """Valida a saída do modelo contra a rubrica — por código, não por confiança."""
    if saida.nao_aplica and saida.conceito is None:
        if q.nao_aplica:
            return _avaliacao_base(
                q,
                SituacaoQuesito.NAO_APLICA,
                descritor_atribuido=q.nao_aplica,
                justificativa=saida.justificativa,
                elementos_esperados=saida.elementos_esperados,
                apontamentos=saida.apontamentos,
                confianca=saida.confianca,
            )
        # O quesito não prevê "não se aplica" (os específicos nascem desta
        # questão, então sempre se aplicam). Não fabricamos conceito: o
        # quesito sai da nota, e a sinalização torna isso visível.
        return _avaliacao_base(
            q,
            SituacaoQuesito.FALHOU,
            justificativa=saida.justificativa,
            elementos_esperados=saida.elementos_esperados,
            apontamentos=saida.apontamentos,
            confianca="baixa",
            motivo_falha="o corretor marcou 'não se aplica' num quesito que não prevê essa opção",
        )

    if saida.conceito is None:
        return _avaliacao_base(
            q,
            SituacaoQuesito.FALHOU,
            justificativa=saida.justificativa,
            apontamentos=saida.apontamentos,
            motivo_falha="o corretor não atribuiu conceito",
        )

    conceito = saida.conceito
    if conceito not in q.descritores:
        ajustado = max(0, min(conceito, q.conceito_maximo))
        # Descritor vazio no meio da escala não deveria existir, mas se existir
        # escolhemos o descritor válido imediatamente abaixo — o lado prudente.
        validos = sorted(k for k in q.descritores if k <= ajustado) or [min(q.descritores)]
        logger.warning(f"⚠️ {q.id}: conceito {conceito} fora da rubrica; ajustado para {validos[-1]}")
        conceito = validos[-1]

    return _avaliacao_base(
        q,
        SituacaoQuesito.AVALIADO,
        conceito=conceito,
        descritor_atribuido=q.descritores.get(conceito),
        justificativa=saida.justificativa,
        elementos_esperados=saida.elementos_esperados,
        apontamentos=saida.apontamentos,
        confianca=saida.confianca,
    )


async def _avaliar_especifico(
    q: QuesitoRubrica, contexto: dict[str, str], semaforo: asyncio.Semaphore
) -> AvaliacaoQuesito:
    nao_aplica = (
        f"Não se aplica — {q.nao_aplica} (use nao_aplica=true só se for o caso)"
        if q.nao_aplica
        else "Este quesito SEMPRE se aplica: nao_aplica deve ser false."
    )
    prompt = P.PROMPT_QUESITO.format(
        **contexto,
        id_quesito=q.id,
        nome_quesito=q.nome,
        descritores=P.formatar_descritores(q.descritores),
        nao_aplica=nao_aplica,
        conceito_maximo=q.conceito_maximo,
    )
    async with semaforo:
        try:
            saida = await _chamar_llm_json(prompt, SaidaLLMQuesito, f"correcao_{q.id}")
        except Exception as e:
            logger.error(f"❌ Quesito {q.id} ({q.nome}) falhou: {e}")
            return _avaliacao_base(q, SituacaoQuesito.FALHOU, motivo_falha=str(e)[:500])
    return _converter_saida(q, saida)


async def _avaliar_fixos(
    quesitos: list[QuesitoRubrica],
    contexto: dict[str, str],
    conhecimento: ConhecimentoModalidade,
    semaforo: asyncio.Semaphore,
) -> tuple[list[AvaliacaoQuesito], SaidaLLMChecklist | None]:
    if not quesitos:
        return [], None

    blocos = []
    for q in quesitos:
        linha_na = f"\n  Não se aplica — {q.nao_aplica}" if q.nao_aplica else ""
        blocos.append(
            f"[{q.id}] {q.nome} (conceito de 0 a {q.conceito_maximo})\n"
            f"{P.formatar_descritores(q.descritores)}{linha_na}"
        )
    # Na questão discursiva, a "estrutura" das diretrizes é o formato de
    # apresentação do espelho (blocos rotulados, delimitador), não exigência ao
    # candidato — a primeira correção real descontou paragrafação por falta dos
    # rótulos "Fundamentação Legal / Síntese". Parecer e peça têm estrutura de
    # fato obrigatória, e aí o checklist é a rubrica.
    if conhecimento.tipo_questao == "padrao":
        checklist = (
            "(questão discursiva: não há estrutura formal obrigatória — avalie só "
            "paragrafação, coesão e linguagem técnica; responder a cada pergunta é "
            "cobrado nos quesitos de conteúdo)"
        )
    else:
        checklist = "\n".join(f"- {item}" for item in conhecimento.checklist_estrutural) or (
            "(sem estrutura fixa listada para esta modalidade)"
        )
    prompt = P.PROMPT_CHECKLIST.format(
        **contexto, checklist_estrutural=checklist, quesitos="\n\n".join(blocos)
    )

    async with semaforo:
        try:
            saida = await _chamar_llm_json(prompt, SaidaLLMChecklist, "correcao_fixos")
        except Exception as e:
            logger.error(f"❌ Checklist dos quesitos fixos falhou: {e}")
            return [
                _avaliacao_base(q, SituacaoQuesito.FALHOU, motivo_falha=str(e)[:500])
                for q in quesitos
            ], None

    por_id = {item.id: item for item in saida.itens}
    avaliacoes = []
    for q in quesitos:
        item = por_id.get(q.id)
        if item is None:
            avaliacoes.append(
                _avaliacao_base(
                    q, SituacaoQuesito.FALHOU, motivo_falha="o corretor omitiu este quesito"
                )
            )
        else:
            avaliacoes.append(_converter_saida(q, item))
    return avaliacoes, saida


# =========================================================================== #
#                 Conferência dos trechos citados pelo corretor                #
# =========================================================================== #


def _conferir_trechos(avaliacoes: list[AvaliacaoQuesito], resposta: RespostaExtraida) -> int:
    """
    Confere cada trecho que o corretor atribuiu ao aluno contra o texto real.

    Corrige o número da linha quando o trecho existe em outra linha (o modelo
    erra a contagem com frequência), e marca `trecho_verificado=False` quando o
    trecho não existe — citação inventada pelo corretor é o mesmo defeito que a
    geração combate nas citações jurídicas, e não pode chegar ao aluno sem aviso.

    Devolve quantos trechos não foram localizados.
    """
    total_linhas = len(resposta.linhas)
    nao_localizados = 0
    for av in avaliacoes:
        for ap in av.apontamentos:
            ap.linhas = [n for n in ap.linhas if 1 <= n <= total_linhas]
            if not ap.trecho_resposta:
                continue
            encontradas = localizar_trecho(ap.trecho_resposta, resposta.linhas)
            if encontradas:
                ap.trecho_verificado = True
                if not set(ap.linhas) & set(encontradas):
                    ap.linhas = encontradas
            else:
                ap.trecho_verificado = False
                nao_localizados += 1
        for el in av.elementos_esperados:
            el.linhas = [n for n in el.linhas if 1 <= n <= total_linhas]
            if el.evidencia:
                encontradas = localizar_trecho(el.evidencia, resposta.linhas)
                if encontradas and not set(el.linhas) & set(encontradas):
                    el.linhas = encontradas
    return nao_localizados


# =========================================================================== #
#                                 Devolutiva                                   #
# =========================================================================== #

_ORDEM_GRAVIDADE = {"critica": 0, "relevante": 1, "menor": 2}


def _fmt_linhas(linhas: list[int]) -> str:
    if not linhas:
        return ""
    linhas = sorted(set(linhas))
    if len(linhas) == 1:
        return f"L{linhas[0]:03d}"
    return f"L{linhas[0]:03d}–L{linhas[-1]:03d}"


def _resultado_para_feedback(avaliacoes: list[AvaliacaoQuesito], max_chars: int = 14000) -> str:
    partes = []
    for av in avaliacoes:
        if av.situacao == SituacaoQuesito.AVALIADO:
            cabeca = f"[{av.id}] {av.nome} — conceito {av.conceito}/{av.conceito_maximo}"
        else:
            cabeca = f"[{av.id}] {av.nome} — {av.situacao.value}"
        linhas = [cabeca, f"  justificativa: {av.justificativa[:500]}"]
        for ap in sorted(av.apontamentos, key=lambda a: _ORDEM_GRAVIDADE[a.gravidade.value]):
            local = _fmt_linhas(ap.linhas)
            linhas.append(
                f"  - ({ap.tipo.value}/{ap.gravidade.value}{' · ' + local if local else ''}) "
                f"{ap.descricao[:300]} → {ap.como_corrigir[:200]}"
            )
        partes.append("\n".join(linhas))
    texto = "\n\n".join(partes)
    return texto if len(texto) <= max_chars else texto[:max_chars] + "\n[...]"


def _feedback_deterministico(avaliacoes: list[AvaliacaoQuesito]) -> SaidaLLMFeedback:
    """Fallback quando a chamada de devolutiva falha: nada inventado, só o que os quesitos dizem."""
    erros: list[tuple[int, str]] = []
    fortes: list[str] = []
    for av in avaliacoes:
        for ap in av.apontamentos:
            local = _fmt_linhas(ap.linhas)
            prefixo = f"[{av.id}{' · ' + local if local else ''}]"
            if ap.tipo == TipoApontamento.ACERTO:
                fortes.append(f"{prefixo} {ap.descricao}")
            else:
                erros.append((_ORDEM_GRAVIDADE[ap.gravidade.value], f"{prefixo} {ap.descricao}"))
    erros.sort(key=lambda e: e[0])
    return SaidaLLMFeedback(
        resumo_geral=(
            "Devolutiva gerada automaticamente a partir dos apontamentos por quesito "
            "(a síntese redigida não pôde ser obtida)."
        ),
        principais_erros=[e for _, e in erros[:6]],
        pontos_fortes=fortes[:4],
        recomendacoes_estudo=[],
    )


# =========================================================================== #
#                                  Entrada                                     #
# =========================================================================== #


async def corrigir_resposta(
    questao: QuestaoJuridica,
    resposta: RespostaExtraida,
    *,
    origem_questao: str = "repositorio",
    verificar_vigencia: bool = True,
    nota_maxima: float = 10.0,
) -> ResultadoCorrecao:
    """Corrige `resposta` contra o espelho de `questao`. Não levanta por falha de LLM."""
    inicio = time.time()
    id_correcao = f"corr_{uuid.uuid4().hex[:12]}"
    medidor = iniciar_medicao()
    tipo_questao = str(getattr(questao.tipo_questao, "value", questao.tipo_questao))
    tipo_peca = (
        str(getattr(questao.tipo_peca, "value", questao.tipo_peca)) if questao.tipo_peca else None
    )

    logger.info(
        f"📝 Correção {id_correcao} · questão {questao.id_questao} · {tipo_questao}"
        f"{'/' + tipo_peca if tipo_peca else ''} · {resposta.total_palavras} palavras"
    )

    rubrica = montar_rubrica(questao)
    conhecimento = conhecimento_modalidade(tipo_questao, tipo_peca)

    sinalizacoes = _sinais_deterministicos(questao, resposta)
    citacoes = _citacoes_aluno(questao, resposta)

    apurado: dict[str, dict[str, Any]] = {}
    if verificar_vigencia and os.getenv("CORRECAO_VERIFICAR_VIGENCIA", "true").lower() != "false":
        sinais_vigencia, apurado = await _verificar_vigencia(resposta, citacoes)
        sinalizacoes.extend(sinais_vigencia)

    contexto = _contexto_comum(questao, resposta, conhecimento, _bloco_vigencia(apurado))
    semaforo = asyncio.Semaphore(max(1, CONCORRENCIA_LLM))

    nao_avaliaveis = [
        _avaliacao_base(
            q,
            SituacaoQuesito.NAO_AVALIAVEL,
            justificativa="Não se mede num texto digitado (ex.: margens da folha de resposta).",
        )
        for q in rubrica
        if not q.avaliavel_em_texto
    ]
    fixos = [q for q in rubrica if q.avaliavel_em_texto and q.origem == OrigemQuesito.FIXO]
    especificos = [
        q for q in rubrica if q.avaliavel_em_texto and q.origem == OrigemQuesito.ESPECIFICO
    ]

    resultado_fixos, especificos_avaliados = await asyncio.gather(
        _avaliar_fixos(fixos, contexto, conhecimento, semaforo),
        asyncio.gather(*(_avaliar_especifico(q, contexto, semaforo) for q in especificos)),
    )
    avaliacoes_fixos, checklist = resultado_fixos

    ordem = {q.id: i for i, q in enumerate(rubrica)}
    avaliacoes = sorted(
        [*avaliacoes_fixos, *especificos_avaliados, *nao_avaliaveis],
        key=lambda a: ordem.get(a.id, 999),
    )

    if checklist is not None and checklist.peca_adequada is False:
        sinalizacoes.append(
            Sinalizacao(
                codigo="peca_inadequada",
                severidade="alta",
                detalhe=(
                    f"A resposta parece ter redigido "
                    f"'{checklist.peca_identificada or 'outra peça'}', e não "
                    f"{conhecimento.rotulo}. "
                    f"{checklist.observacao_estrutura or ''}"
                ).strip(),
            )
        )

    nao_localizados = _conferir_trechos(avaliacoes, resposta)
    total_trechos = sum(1 for a in avaliacoes for ap in a.apontamentos if ap.trecho_resposta)
    if nao_localizados:
        sinalizacoes.append(
            Sinalizacao(
                codigo="trecho_nao_localizado",
                severidade="baixa",
                detalhe=(
                    f"{nao_localizados} de {total_trechos} trecho(s) atribuídos à resposta não "
                    "foram localizados literalmente no texto (marcados com "
                    "trecho_verificado=false)."
                ),
            )
        )

    for av in avaliacoes:
        if av.situacao == SituacaoQuesito.FALHOU and av.motivo_falha and "não se aplica" in av.motivo_falha:
            sinalizacoes.append(
                Sinalizacao(
                    codigo="quesito_desconsiderado",
                    severidade="media",
                    detalhe=f"{av.id} ({av.nome}): {av.motivo_falha}. Saiu da nota.",
                )
            )

    nota = calcular_nota(avaliacoes, nota_maxima=nota_maxima)

    feedback: SaidaLLMFeedback
    if nota is None:
        feedback = _feedback_deterministico(avaliacoes)
    else:
        prompt_feedback = P.PROMPT_FEEDBACK.format(
            rotulo=conhecimento.rotulo,
            disciplina=questao.disciplina,
            nota=f"{nota.nota_final:.2f} de {nota.nota_maxima:.0f}",
            resultado_quesitos=_resultado_para_feedback(avaliacoes),
            sinalizacoes="\n".join(f"- [{s.codigo}] {s.detalhe}" for s in sinalizacoes)
            or "(nenhuma)",
        )
        try:
            feedback = await _chamar_llm_json(prompt_feedback, SaidaLLMFeedback, "correcao_feedback")
        except Exception as e:
            logger.warning(f"⚠️ Devolutiva por LLM falhou, usando a determinística: {e}")
            feedback = _feedback_deterministico(avaliacoes)

    falhas = sum(1 for a in avaliacoes if a.situacao == SituacaoQuesito.FALHOU)
    if nota is None:
        status, mensagem = "error", "Nenhum quesito pôde ser avaliado."
    elif falhas:
        status, mensagem = "partial", f"Correção concluída com {falhas} quesito(s) sem avaliação."
    else:
        status, mensagem = "success", "Correção concluída."

    duracao = time.time() - inicio
    resultado = ResultadoCorrecao(
        id_correcao=id_correcao,
        id_questao=questao.id_questao,
        status=status,
        origem_questao=origem_questao,  # type: ignore[arg-type]
        disciplina=questao.disciplina,
        tipo_questao=tipo_questao,
        tipo_peca=tipo_peca,
        nota=nota,
        quesitos=avaliacoes,
        resumo_geral=feedback.resumo_geral,
        principais_erros=feedback.principais_erros,
        pontos_fortes=feedback.pontos_fortes,
        recomendacoes_estudo=feedback.recomendacoes_estudo,
        sinalizacoes=sinalizacoes,
        citacoes_aluno=citacoes,
        resposta={
            "formato": resposta.formato.value,
            "nome_arquivo": resposta.nome_arquivo,
            "total_linhas": resposta.total_linhas,
            "total_paragrafos": resposta.total_paragrafos,
            "total_palavras": resposta.total_palavras,
            "avisos": resposta.avisos,
        },
        metadados={
            "versao_corretor": VERSAO_CORRETOR,
            "modelo": modelo_em_uso(),
            "tempo_execucao_segundos": round(duracao, 2),
            "uso_tokens": medidor.resumo(),
            "quesitos_total": len(avaliacoes),
            "quesitos_falhos": falhas,
            "trechos_citados": total_trechos,
            "trechos_nao_localizados": nao_localizados,
            "peca_identificada": checklist.peca_identificada if checklist else None,
            "vigencia_apurada": apurado,
            "timestamp": datetime.now().isoformat(),
            "modo": "observacao",
        },
        mensagem=mensagem,
    )

    logger.info(
        f"✅ Correção {id_correcao}: {status} · nota "
        f"{nota.nota_final if nota else '—'} · {duracao:.1f}s · "
        f"{medidor.tokens_total} tokens em {len(medidor.chamadas)} chamada(s)"
    )
    _salvar_correcao(resultado, resposta)
    return resultado


# =========================================================================== #
#                                Persistência                                  #
# =========================================================================== #


def _dir_correcoes() -> Path:
    return Path(os.getenv("CORRECOES_DIR", "outputs/correcoes"))


def _salvar_correcao(resultado: ResultadoCorrecao, resposta: RespostaExtraida) -> None:
    """
    Guarda a correção junto com o texto corrigido, no volume persistente.

    É o insumo da calibração contra corretor humano (doc 05 §6): sem a resposta
    e os conceitos lado a lado, não há como medir concordância depois. Falha aqui
    é log, nunca erro da rota — a correção já foi paga.
    """
    try:
        destino = _dir_correcoes()
        destino.mkdir(parents=True, exist_ok=True)
        dados = {
            "correcao": resultado.model_dump(mode="json"),
            "resposta_texto": resposta.texto,
        }
        caminho = destino / f"{resultado.id_correcao}.json"
        temporario = caminho.with_suffix(".json.tmp")
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(temporario, caminho)
    except Exception as e:
        logger.warning(f"⚠️ Correção {resultado.id_correcao} não foi persistida: {e}")


_ID_SEGURO = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def obter_correcao(id_correcao: str) -> dict[str, Any] | None:
    if not _ID_SEGURO.match(id_correcao or ""):
        raise ValueError("id_correcao inválido")
    caminho = _dir_correcoes() / f"{id_correcao}.json"
    if not caminho.exists():
        return None
    return json.loads(caminho.read_text(encoding="utf-8"))
