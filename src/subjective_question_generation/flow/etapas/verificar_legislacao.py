"""
Etapa: Verificar a legislação citada no texto gerado.

O gatilho é **o texto produzido**, não a disposição do modelo.

No serviço oral a regra era "sempre que uma lei for citada, conferir a
vigência", implementada como ferramenta que o agente decidia chamar. Em
execução real ele chamou numa geração e não chamou na seguinte. O requisito,
porém, é sobre o texto, não sobre o agente — então a varredura passou a ser
determinística e pós-geração.

Aqui isso é mais simples ainda: o fluxo não é agêntico, é encadeamento de
prompts. Não existe "agente que decide chamar a ferramenta"; existe um nó do
grafo que sempre roda.

## Modo observação

Nesta fase o nó apenas **apura e registra**. Ele não altera prompt, não bloqueia
e não regenera nada. É deliberado:

- primeiro se mede a taxa real de citação de dispositivo revogado sobre
  execuções reais, depois se decide barrar;
- um gate que reprova no primeiro dia, sem série histórica, reprova em massa
  por erro de apuração — e ensina a equipe a desligá-lo.

Duas fontes se compõem: o **Senado** diz se o dispositivo ainda vale (ele
publica o grafo de alterações e revogações, mas não serve texto de lei) e o
**Planalto** diz qual é a redação vigente (ele consolida o texto, mas não diz o
que foi revogado). A falha de uma não anula a outra.

Ver docs/tranferencia-subjetivas/03-integracao-langgraph.md §4.2.
"""

from __future__ import annotations

import os

from loguru import logger

from ...models.schemas import FlowState
from ...research.legislacao import consultar_legislacao, formatar_norma
from ...research.sources.planalto import PlanaltoClient
from ...research.sources.senado_legis import (
    SenadoLegisClient,
    extrair_citacoes_de_norma,
)

# Teto de normas apuradas por geração.
#
# Cada norma custa até duas requisições (Senado + Planalto), então o teto é
# também orçamento de latência. Mas a razão principal é ruído: um padrão de
# resposta que cita quinze normas quase sempre está enumerando legislação de
# passagem, e apurar todas polui o relatório sem acrescentar lastro. As
# primeiras são as que sustentam o argumento.
LIMITE_CITACOES = 12


def _pipeline_ligado() -> bool:
    """
    Interruptor de rollback (`USE_EVIDENCE_PIPELINE`).

    Com `false`, todo nó novo vira passthrough. Existe desde esta fase porque
    sem ele a injeção da âncora nos prompts seria inentregável em produção:
    não haveria como desligar sem redeploy.
    """
    return os.getenv("USE_EVIDENCE_PIPELINE", "true").strip().lower() != "false"


def _texto_gerado(state: FlowState) -> str:
    """
    O que o modelo efetivamente produziu.

    Inclui o texto de apoio, as perguntas e o padrão de resposta: a citação
    inventada aparece em qualquer um dos três, e a do enunciado é a mais grave,
    porque chega ao candidato.
    """
    partes = [
        state.texto_apoio,
        *(state.perguntas or []),
        state.padrao_resposta,
    ]
    return "\n".join(p for p in partes if p)


async def verificar_legislacao_citada(state: FlowState, log_results: bool = True) -> None:
    """
    Varre o texto gerado, apura a vigência de cada norma citada e obtém o texto
    consolidado do dispositivo.

    Nunca levanta: esta etapa é observação. Uma falha aqui não pode custar uma
    geração já paga — ela vira registro em `fontes_com_falha`.
    """
    if log_results:
        logger.info("🔄 ETAPA: Verificar Legislação Citada")

    if not _pipeline_ligado():
        logger.info("⏭️ USE_EVIDENCE_PIPELINE=false — verificação de legislação desligada")
        return

    try:
        texto = _texto_gerado(state)
        if not texto.strip():
            logger.warning("⚠️ Nenhum texto gerado para verificar")
            return

        citacoes = extrair_citacoes_de_norma(texto, limite=LIMITE_CITACOES)

        # `identificavel` separa a norma que dá para consultar ("Lei 8.112/1990")
        # da menção solta que não identifica dispositivo. Registrar as duas,
        # distinguindo-as: a segunda não é erro, é citação genérica.
        identificaveis = [c for c in citacoes if c.identificavel]

        if log_results:
            logger.info(
                f"📜 {len(identificaveis)} norma(s) identificável(is) "
                f"de {len(citacoes)} citação(ões) no texto gerado"
            )

        # Um par de clientes para a execução inteira, não um por citação: abrir
        # conexão por norma desperdiça handshake e impede o circuit breaker de
        # acumular histórico entre elas.
        async with SenadoLegisClient() as senado, PlanaltoClient() as planalto:
            for citacao in identificaveis:
                try:
                    dados = await consultar_legislacao(
                        senado, planalto, str(citacao), citacao.artigo or ""
                    )
                except Exception as e:
                    # Falha de UMA norma não interrompe as demais.
                    logger.warning(f"   ⚠️ {citacao}: {e}")
                    state.fontes_com_falha[f"legislacao[{citacao}]"] = f"{type(e).__name__}: {e}"
                    continue

                state.legislacao_consultada.append(dados)

                if log_results:
                    artigo = f", art. {dados['artigo']}" if dados.get("artigo") else ""
                    situacao = dados.get("situacao") or "vigência não apurada"
                    marca = "🚫" if dados.get("revogado") else "·"
                    logger.info(f"   {marca} {dados['norma']}{artigo}: {situacao}")

        state.contexto_legislacao = "\n\n".join(
            formatar_norma(d) for d in state.legislacao_consultada
        )

        if state.dispositivos_revogados:
            # Registra, não bloqueia. Primeiro se mede a taxa real sobre
            # execuções reais; depois se decide barrar.
            logger.warning(
                f"🚫 Dispositivo revogado citado: {', '.join(state.dispositivos_revogados)}"
            )

    except Exception as e:
        # Observação não pode derrubar geração.
        logger.warning(f"⚠️ Falha ao verificar legislação citada: {e}")
        state.fontes_com_falha["verificacao_legislacao"] = f"{type(e).__name__}: {e}"
