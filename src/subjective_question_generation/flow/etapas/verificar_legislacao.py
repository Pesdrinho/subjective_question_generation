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

A consulta de vigência ao Senado e do texto consolidado ao Planalto entra na
fase seguinte. Por ora, o que se registra é **o que o modelo citou**, que já é
a métrica "normas citadas por questão" da linha de base.

Ver docs/tranferencia-subjetivas/03-integracao-langgraph.md §4.2.
"""

from __future__ import annotations

import os

from loguru import logger

from ...models.schemas import FlowState
from ...research.sources.senado_legis import extrair_citacoes_de_norma

# Teto de normas apuradas por geração.
#
# Não é sobre custo — nesta fase não há chamada de rede. É sobre ruído: um
# padrão de resposta que cita quinze normas quase sempre está enumerando
# legislação de passagem, e apurar todas polui o relatório sem acrescentar
# lastro. As primeiras são as que sustentam o argumento.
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


def verificar_legislacao_citada(state: FlowState, log_results: bool = True) -> None:
    """
    Varre o texto gerado e registra cada norma citada.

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

        state.legislacao_consultada = [
            {
                "norma": c.rotulo,
                "sigla": c.sigla,
                "numero": c.numero,
                "ano": c.ano,
                "artigo": c.artigo,
                "urn": c.urn,
                # Preenchidos na fase seguinte, quando Senado e Planalto entrarem.
                # `None` é "não apurado"; `False` seria "apurado e está vigente".
                "situacao": None,
                "revogado": None,
                "texto_obtido": False,
            }
            for c in identificaveis
        ]

        if log_results:
            logger.info(
                f"📜 {len(identificaveis)} norma(s) identificável(is) "
                f"de {len(citacoes)} citação(ões) no texto gerado"
            )
            for d in state.legislacao_consultada:
                artigo = f", art. {d['artigo']}" if d["artigo"] else ""
                logger.info(f"   · {d['norma']}{artigo}")

    except Exception as e:
        # Observação não pode derrubar geração.
        logger.warning(f"⚠️ Falha ao verificar legislação citada: {e}")
        state.fontes_com_falha["verificacao_legislacao"] = f"{type(e).__name__}: {e}"
