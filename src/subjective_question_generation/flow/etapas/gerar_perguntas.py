"""
Etapa: Gerar Perguntas

Gera perguntas estruturadas baseadas no texto de apoio já gerado.
"""

import re
from typing import Any, List

from loguru import logger

from ...models.schemas import FlowState
from ...question_config.blocos_evidencia import bloco_para_prompt
from ...utils.llms import gemini_flash
from ...utils.prompt_templates import formatar_prompt_com_validacao
from ...utils.uso_tokens import invocar_com_medicao

MODALIDADES_COMANDO_UNICO = {"peca", "parecer"}

# Conectores que abrem o direcionamento depois do "em favor de quem":
# "..., abordando toda a matéria de defesa, inclusive no que tange a...".
_CONECTOR_DE_PISTA = re.compile(
    r"\s*(?:,|;|:|—|–|\s-\s)?\s+(?:abordando|alegando|arguindo|demonstrando|fundamentando|"
    r"requerendo|pleiteando|pugnando|formulando|sustentando|impugnando|apresentando|"
    r"enfrentando|analisando|observando|considerando|discorrendo|manifestando-se|"
    r"inclusive|especialmente|notadamente|sobretudo|bem como|no que tange|no tocante|"
    r"de modo a|de forma a|a fim de|com o objetivo de|com vistas a)\b",
    re.IGNORECASE,
)
# Fim da primeira frase: ponto seguido de espaço e letra maiúscula. Não corta
# abreviações como "art. 5º" ou "n. 123", que seguem com minúscula ou dígito.
_FIM_DA_FRASE = re.compile(r"(?<!\bart)(?<!\bn)(?<!\bnº)\.\s+(?=[A-ZÁÉÍÓÚÂÊÔÃÕÇ])")


def _modalidade(tipo_questao: Any) -> str:
    return str(getattr(tipo_questao, "value", tipo_questao) or "")


def aparar_comando(comando: str) -> str:
    """
    Reduz o comando de peça ou parecer à primeira frase, sem direcionamento.

    Mantém posição, ordem e "em favor de quem"; corta a partir do primeiro
    conector que abre roteiro ("abordando", "inclusive", "bem como"...) e
    descarta frases seguintes ("Em sua peça...", "No mérito...").
    """
    texto = " ".join((comando or "").split())
    fim = _FIM_DA_FRASE.search(texto)
    if fim:
        texto = texto[: fim.start()]
    pista = _CONECTOR_DE_PISTA.search(texto)
    if pista:
        texto = texto[: pista.start()]
    texto = texto.rstrip(" ,;:—–-.")
    return f"{texto}." if texto else (comando or "").strip()


def gerar_perguntas(state: FlowState, log_results: bool = True) -> None:
    """
    Gera perguntas estruturadas baseadas no texto de apoio.
    
    Args:
        state: Estado do fluxo LangGraph
        log_results: Se deve fazer log dos resultados
    """
    
    if log_results:
        logger.info("🔄 ETAPA: Gerar Perguntas")
    
    try:
        # Obter dados necessários do state
        disciplina = state.disciplina
        texto_apoio = state.texto_apoio
        prompts_config = state.prompts or {}
        templates = prompts_config.get("templates", {})
        numero_perguntas = state.numero_perguntas
        numero_quesitos_variaveis = state.numero_quesitos_variaveis
        
        if log_results:
            logger.info("📥 ENTRADA RECEBIDA:")
            logger.info(f"  📚 Disciplina: {disciplina}")
            logger.info(f"  📝 Texto apoio: {len(texto_apoio)} chars")
            logger.info(f"  📋 Templates disponíveis: {list(templates.keys())}")
            logger.info(f"  📊 Número perguntas: {numero_perguntas}")
            logger.info(f"  📊 Número quesitos variáveis: {numero_quesitos_variaveis}")
            logger.info("  📖 Preview do texto de apoio recebido:")
            preview = texto_apoio[:200] + "..." if len(texto_apoio) > 200 else texto_apoio
            logger.info(f"    {preview}")
        
        # Verificar se temos o prompt necessário
        if "gerar_perguntas" not in templates:
            raise ValueError("Prompt essencial não encontrado: gerar_perguntas")
        
        # GERAR PERGUNTAS
        if log_results:
            logger.info("❓ Gerando perguntas estruturadas baseadas no texto de apoio...")
        
        # Usar PromptTemplate direto do state
        template_perguntas = templates["gerar_perguntas"]
        variaveis_perguntas = {
            "disciplina": disciplina,
            "texto_apoio": texto_apoio,
            "numero_perguntas": numero_perguntas,
            "contexto_pesquisa": state.contexto_pesquisa or "Nenhum contexto adicional disponível.",
            # Mesmo material do texto de apoio, com o mesmo anti-spoiler: o
            # comando não pode entregar a tese ao candidato.
            "bloco_evidencia": bloco_para_prompt("perguntas", state),
        }
        prompt_perguntas = formatar_prompt_com_validacao(
            template_perguntas,
            variaveis_perguntas,
            "gerar_perguntas"
        )
        
        resultado_perguntas = invocar_com_medicao(gemini_flash, prompt_perguntas, "gerar_perguntas")
        perguntas_raw = resultado_perguntas.content.strip()
        
        # Processar perguntas (assumindo formato de lista numerada)
        perguntas = _processar_perguntas(perguntas_raw)

        # Peça e parecer têm um único comando, que para no "em favor de quem".
        # Se o modelo ainda listar o que tratar, a trava corta o direcionamento.
        if _modalidade(state.tipo_questao) in MODALIDADES_COMANDO_UNICO and perguntas:
            comando = aparar_comando(perguntas[0])
            if comando != perguntas[0] or len(perguntas) > 1:
                logger.warning(
                    f"✂️ Comando aparado para não dar pistas: '{perguntas[0][:160]}' → '{comando}'"
                )
            perguntas = [comando]
        
        if log_results:
            logger.info(f"✅ {len(perguntas)} perguntas geradas com sucesso")
            logger.info("🔍 Verificação de conexão:")
            logger.info(f"  📝 Texto apoio usado: {len(texto_apoio)} chars")
            logger.info(f"  ❓ Perguntas geradas: {len(perguntas)} itens")
        
        # Salvar no estado
        state.perguntas = perguntas
        state.current_step = "questions_generated"
        
        if log_results:
            logger.info("✅ SAÍDA: Perguntas geradas com sucesso")
            logger.info(f"  ❓ Perguntas: {len(perguntas)} itens")
            for i, pergunta in enumerate(perguntas, 1):
                preview = pergunta[:80] + "..." if len(pergunta) > 80 else pergunta
                logger.info(f"    {i}. {preview}")
            logger.info(f"  📊 Current Step: {state.current_step}")
            logger.info(f"  🔗 Transmissão: texto_apoio ({len(texto_apoio)} chars) → perguntas ({len(perguntas)} itens) ✓")
        
        # ✅ FUNÇÃO NÃO RETORNA NADA - MODIFICA O STATE DIRETAMENTE
        
    except Exception as e:
        logger.error(f"❌ Erro ao gerar perguntas: {e}")
        raise


def _processar_perguntas(perguntas_raw: str) -> List[str]:
    """
    Processa o texto bruto de perguntas para extrair lista limpa.
    
    Args:
        perguntas_raw: Texto bruto com perguntas
        
    Returns:
        Lista de perguntas processadas
    """
    import re
    
    # Dividir por linhas e limpar
    linhas = perguntas_raw.split('\n')
    perguntas = []
    
    for linha in linhas:
        linha = linha.strip()
        if not linha:
            continue
            
        # Remover numeração (1., 2., etc.)
        linha_limpa = re.sub(r'^\d+\.\s*', '', linha)
        
        # Remover marcadores (-,*, etc.)
        linha_limpa = re.sub(r'^[-*]\s*', '', linha_limpa)
        
        if linha_limpa and len(linha_limpa) > 10:  # Filtrar linhas muito curtas
            perguntas.append(linha_limpa)
    
    return perguntas


