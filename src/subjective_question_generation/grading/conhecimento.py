"""
Conhecimento de domínio da correção, extraído dos prompts de GERAÇÃO.

Requisito explícito: todo o conhecimento usado para gerar a questão deve ser
reaproveitado na correção. Os prompts de `question_config/**/prompts.py` já
dizem, por modalidade, o que é um bom espelho — aderência ao enunciado,
correção jurídica, estilo PGE/AGU, estrutura obrigatória da peça, validação de
vigência — e o que avaliar nele. Reescrever isso num prompt de correção criaria
duas fontes de verdade que divergem no primeiro ajuste; por isso o texto é
EXTRAÍDO programaticamente, por marcadores, e não copiado.

Marcadores usados (conferidos nos 8 módulos de prompts):

- `PROMPT_PADRAO_RESPOSTA`: de "DIRETRIZES OBRIGATÓRIAS" até "FORMATO DO TEXTO"
  (ou "LEMBRETE FINAL", se aquele faltar). "FORMATO DO TEXTO" fica de fora
  porque instrui o LLM gerador a não usar markdown/bullets — critério de
  renderização, não jurídico, que levaria o corretor a descontar do candidato
  um título ou um marcador;
- `PROMPT_QUESITOS_VARIAVEIS`: seções em negrito "FOCO DE AVALIAÇÃO",
  "OBSERVAÇÃO GERAL", "INSTRUÇÃO DE GABARITO" e, na petição inicial (que não tem
  FOCO), "QUESITOS OBRIGATÓRIOS". O prompt é código morto na geração, mas é
  exatamente o "o que avaliar" de cada modalidade;
- `PROMPT_TEXTO_APOIO`: "MECANISMO DE COERÊNCIA TEMPORAL" (só peças) — a conta
  de datas que sustenta tempestividade e prescrição;
- `_REGRAS_DE_CITACAO` de `blocos_evidencia.py`, com um enquadramento próprio.

Os textos devolvidos são CRUS e destinam-se a entrar como VALOR de variável num
`str.format`/`PromptTemplate` — valor não é reescaneado, então chave literal
não quebra nada. Mesmo assim, os placeholders do template de origem são
resolvidos aqui (`{disciplina}` vira texto neutro, `{{`/`}}` viram chave
simples): nenhum `{nome}` sobrevive, e os testes garantem isso.
"""

from __future__ import annotations

import re
import string
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from loguru import logger

from ..models.schemas import TipoPeca, TipoQuestao
from ..question_config.blocos_evidencia import _REGRAS_DE_CITACAO
from ..question_config.prompt_selector import prompt_selector

# --------------------------------------------------------------------------- #
#                         Marcadores nos prompts de geração                    #
# --------------------------------------------------------------------------- #

MARCADOR_DIRETRIZES = "DIRETRIZES OBRIGATÓRIAS"
# Em ordem de preferência: o primeiro encontrado depois do início encerra a seção.
MARCADORES_FIM_DIRETRIZES: tuple[str, ...] = ("FORMATO DO TEXTO", "LEMBRETE FINAL")
MARCADOR_COERENCIA = "MECANISMO DE COERÊNCIA TEMPORAL"

# Títulos (normalizados: sem acento, maiúsculas) das seções de "o que avaliar"
# no PROMPT_QUESITOS_VARIAVEIS. A petição inicial não tem FOCO; tem a lista de
# quesitos obrigatórios, que cumpre o mesmo papel.
TITULOS_FOCO: tuple[str, ...] = (
    "FOCO DE AVALIACAO",
    "OBSERVACAO GERAL",
    "INSTRUCAO DE GABARITO",
    "QUESITOS OBRIGATORIOS",
)

# Itens da estrutura do espelho que só fazem sentido para o LLM gerador. O
# delimitador "--- RESPOSTA À PERGUNTA X ---" organiza a saída do modelo; exigir
# isso do candidato seria descontar por não seguir uma convenção interna.
ITENS_EXCLUSIVOS_DO_GERADOR: tuple[str, ...] = ("delimitador",)

# O que entra no lugar de um placeholder do template de origem. Nos trechos
# extraídos hoje só `{disciplina}` poderia aparecer; os demais caem no genérico.
_SUBSTITUTOS_PLACEHOLDER = {"disciplina": "[disciplina da questão]"}

_ROTULOS_MODALIDADE = {
    TipoQuestao.PADRAO: "Questão discursiva",
    TipoQuestao.PARECER: "Parecer jurídico",
}
_ROTULOS_PECA = {
    TipoPeca.PETICAO_INICIAL: "Petição inicial",
    TipoPeca.CONTESTACAO: "Contestação",
    TipoPeca.APELACAO: "Apelação",
    TipoPeca.AGRAVO_INSTRUMENTO: "Agravo de instrumento",
    TipoPeca.RECURSO_ESPECIAL: "Recurso especial",
    TipoPeca.RECURSO_EXTRAORDINARIO: "Recurso extraordinário",
}

# --------------------------------------------------------------------------- #
#                      Enquadramentos próprios da correção                     #
# --------------------------------------------------------------------------- #
# Os textos extraídos foram escritos para quem GERA. Estes parágrafos dizem ao
# corretor como lê-los — sem eles, "elabore a peça completa" vira ordem, e
# "cite só o que está no material acima" vira exigência impossível ao candidato.

_ENQUADRAMENTO_DIRETRIZES = (
    "Estas são as diretrizes com que o padrão de resposta foi redigido. Na correção, "
    "leia-as como o que se espera da resposta do candidato: aderência aos fatos do "
    "enunciado, correção jurídica, estilo técnico e, quando houver, a estrutura "
    "obrigatória. A extensão indicada é a do espelho, não um critério autônomo de "
    "desconto; instruções dirigidas a quem redigiu o espelho (sugestão de linhas, "
    "organização da saída) não se aplicam ao candidato."
)

_ENQUADRAMENTO_FOCO = (
    "Na geração, estes itens orientaram a criação dos quesitos específicos. Na correção, "
    "são o recorte do que esta modalidade mede: use-os para decidir o que cada quesito "
    "exige, e trate a fundamentação legal esperada como condição do conceito máximo."
)

_ENQUADRAMENTO_CITACAO = (
    "Estas são as regras que o padrão de resposta seguiu ao citar. Na correção, elas "
    "viram critérios: dispositivo revogado usado como fundamento é erro "
    "(fundamentacao_incorreta); norma, súmula, tema ou número de processo inexistente "
    "é erro (fundamentacao_incorreta); citação correta mas não aplicada ao caso não "
    "vale como fundamentação (citacao_sem_aplicacao). O candidato NÃO teve acesso ao "
    "material da geração: precedente ou dispositivo que não está no espelho não é erro "
    "por isso — o que importa é se existe, está vigente e é pertinente ao caso. "
    "Fundamento identificado sem o número exato do artigo, com a regra aplicada "
    "corretamente, é imprecisão, não invenção."
)

_ENQUADRAMENTO_COERENCIA = (
    "Na geração, este mecanismo fixou as datas do caso para que prazos e prescrição "
    "fossem calculáveis. Na correção, refaça a conta com as datas do texto de apoio "
    "para conferir tempestividade, prescrição e decadência alegadas (ou omitidas) "
    "pelo candidato — prazo contado errado é erro jurídico, não imprecisão."
)

_AVISO_TRUNCADO = "\n\n[... conhecimento da modalidade truncado em {n} caracteres ...]"

_RE_REGUA = re.compile(r"^[\s═─━=]+$")
_RE_TITULO_NEGRITO = re.compile(r"^\s*\*\*([^*\n]+)\*\*")
_RE_ITEM_ESTRUTURA = re.compile(r"^\s*\d+\.\s*ESTRUTURA\b")
_RE_ITEM_NUMERADO = re.compile(r"^\s*\d+\.\s+\S")
_RE_PARTE = re.compile(r"^PARTE\s+[IVXLC]+\s*[-–—]\s*(.+?)\s*:?\s*$")
_RE_MARCADOR = re.compile(r"^[-•●]\s+(.+)$")
_RE_SUBITEM = re.compile(r"^(?:[a-z]|\d{1,2})\)\s+(.+)$")
_RE_PLACEHOLDER = re.compile(r"\{\w+\}")


# --------------------------------------------------------------------------- #
#                                    Modelo                                    #
# --------------------------------------------------------------------------- #


@dataclass(frozen=True, slots=True)
class ConhecimentoModalidade:
    """
    O que a geração sabe sobre uma modalidade, pronto para o corretor.

    Imutável porque é compartilhado pelo cache entre correções concorrentes —
    por isso `checklist_estrutural` é tupla, não lista.
    """

    tipo_questao: str
    tipo_peca: str | None
    rotulo: str
    diretrizes_espelho: str
    foco_avaliacao: str
    coerencia_temporal: str
    regras_citacao: str
    checklist_estrutural: tuple[str, ...]

    def como_texto(self, max_chars: int = 6000) -> str:
        """
        Seções concatenadas com cabeçalhos curtos, no limite de `max_chars`.

        A ordem é a de prioridade — o que sobra para o fim é o primeiro a ser
        cortado: diretrizes (que já trazem a estrutura obrigatória), foco de
        avaliação, regras de citação, coerência temporal. O checklist não entra
        aqui porque já está dentro das diretrizes; o grader o usa à parte.
        """
        secoes = [
            ("DIRETRIZES DO ESPELHO", _ENQUADRAMENTO_DIRETRIZES, self.diretrizes_espelho),
            ("O QUE AVALIAR NESTA MODALIDADE", _ENQUADRAMENTO_FOCO, self.foco_avaliacao),
            ("REGRAS DE CITAÇÃO", "", self.regras_citacao),
            (
                "COERÊNCIA TEMPORAL (prazos e prescrição)",
                _ENQUADRAMENTO_COERENCIA,
                self.coerencia_temporal,
            ),
        ]
        blocos = [
            f"[{titulo}]\n" + "\n\n".join(p for p in (enquadramento, corpo) if p)
            for titulo, enquadramento, corpo in secoes
            if corpo
        ]
        texto = "\n\n".join(blocos)
        if len(texto) <= max_chars:
            return texto

        aviso = _AVISO_TRUNCADO.format(n=max_chars)
        limite = max_chars - len(aviso)
        if limite <= 0:
            return texto[:max_chars]
        corte = texto.rfind("\n", 0, limite)
        corpo = texto[: corte if corte > limite // 2 else limite].rstrip()
        logger.warning(
            f"⚠️ Conhecimento de '{self.rotulo}' truncado: {len(texto)} → {max_chars} caracteres"
        )
        return corpo + aviso


# --------------------------------------------------------------------------- #
#                                   Extração                                   #
# --------------------------------------------------------------------------- #


def _sem_acento_maiusculo(texto: str) -> str:
    decomposto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in decomposto if not unicodedata.combining(c)).upper()


def _renderizar_neutro(template: str) -> str:
    """
    Resolve o template como o `str.format` faria, sem os valores reais.

    Usa o próprio parser do Python: `{{`/`}}` viram chave literal e cada campo
    vira texto neutro. Fatiar o template cru antes disso poderia cortar um `{{`
    ao meio ou deixar `{disciplina}` vivo dentro de um trecho.
    """
    partes: list[str] = []
    try:
        for literal, campo, _spec, _conv in string.Formatter().parse(template):
            partes.append(literal)
            if campo is not None:
                partes.append(_SUBSTITUTOS_PLACEHOLDER.get(campo, f"[{campo}]"))
    except ValueError as e:
        # Template que não é f-string válida: segue cru, e o teste de
        # placeholder denuncia se algo sobrou.
        logger.warning(f"⚠️ Template de prompt não pôde ser resolvido ({e}); usado cru")
        return template
    return "".join(partes)


def _limpar(texto: str) -> str:
    """Remove réguas (`═══`), espaço no fim de linha e excesso de linhas vazias."""
    linhas = [linha.rstrip() for linha in texto.splitlines() if not _RE_REGUA.match(linha)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(linhas)).strip()


def _apos_linha(texto: str, marcador: str) -> int | None:
    """Índice logo depois da linha que contém `marcador`, ou None."""
    i = texto.find(marcador)
    if i < 0:
        return None
    fim_linha = texto.find("\n", i)
    return len(texto) if fim_linha < 0 else fim_linha + 1


def _extrair_diretrizes(template_resposta: str) -> str:
    texto = _renderizar_neutro(template_resposta)
    inicio = _apos_linha(texto, MARCADOR_DIRETRIZES)
    if inicio is None:
        logger.warning(f"⚠️ '{MARCADOR_DIRETRIZES}' não encontrado no prompt do espelho")
        return ""
    fim = len(texto)
    for marcador in MARCADORES_FIM_DIRETRIZES:
        j = texto.find(marcador, inicio)
        if j >= 0:
            fim = j
            break
    return _limpar(texto[inicio:fim])


def _extrair_foco(template_quesitos: str) -> str:
    """Seções em negrito de "o que avaliar", cada uma até o próximo título."""
    linhas = _renderizar_neutro(template_quesitos).splitlines()
    secoes: list[str] = []
    atual: list[str] | None = None
    for linha in linhas:
        titulo = _RE_TITULO_NEGRITO.match(linha)
        if titulo:
            if atual is not None:
                secoes.append(_limpar("\n".join(atual)))
            nome = titulo.group(1).strip()
            # Texto na mesma linha do título ("**CONTEXTO:** Use o ...") é conteúdo.
            resto = linha[titulo.end() :].strip()
            cabecalho = f"{nome} {resto}" if resto else nome
            atual = [cabecalho] if _sem_acento_maiusculo(nome).startswith(TITULOS_FOCO) else None
        elif atual is not None:
            atual.append(linha)
    if atual is not None:
        secoes.append(_limpar("\n".join(atual)))
    return "\n\n".join(s for s in secoes if s)


def _extrair_coerencia(template_apoio: str) -> str:
    """O cabeçalho e o bloco contíguo de passos que o segue (até a linha vazia)."""
    linhas = _renderizar_neutro(template_apoio).splitlines()
    inicio = next((i for i, linha in enumerate(linhas) if MARCADOR_COERENCIA in linha), None)
    if inicio is None:
        return ""

    bloco = [linhas[inicio].strip()]
    corpo_iniciado = False
    for linha in linhas[inicio + 1 :]:
        if not linha.strip():
            if corpo_iniciado:
                break
            continue
        corpo_iniciado = True
        bloco.append(linha.rstrip())
    return _limpar("\n".join(bloco)) if corpo_iniciado else ""


def _extrair_checklist(diretrizes: str) -> tuple[str, ...]:
    """
    Itens da seção "N. ESTRUTURA ..." das diretrizes.

    Nas peças recursais a seção é dividida em "PARTE I - Petição de
    Interposição" / "PARTE II - Razões Recursais"; o nome da parte prefixa cada
    item, porque "Qualificação das partes" ou "Fechamento" sem a parte são
    ambíguos. Subitens "a)", "b)" herdam o item-pai terminado em ":", que então
    sai da lista — sozinho ("Cada resposta deve conter") não é verificável.
    """
    linhas = diretrizes.splitlines()
    inicio = next((i for i, linha in enumerate(linhas) if _RE_ITEM_ESTRUTURA.match(linha)), None)
    if inicio is None:
        return ()

    itens: list[str] = []
    pais_com_filhos: set[int] = set()
    parte: str | None = None
    pai: tuple[int, str] | None = None

    for linha in linhas[inicio + 1 :]:
        if _RE_ITEM_NUMERADO.match(linha):
            break  # próximo item das diretrizes ("5. EXTENSÃO")
        conteudo = linha.strip()
        if not conteudo:
            continue
        if m := _RE_PARTE.match(conteudo):
            parte, pai = m.group(1), None
            continue
        prefixo = f"{parte} — " if parte else ""
        if m := _RE_MARCADOR.match(conteudo):
            texto = m.group(1).strip()
            pai = (len(itens), texto.rstrip(":").strip()) if texto.endswith(":") else None
            itens.append(prefixo + texto.rstrip(":").strip())
        elif (m := _RE_SUBITEM.match(conteudo)) and pai is not None:
            pais_com_filhos.add(pai[0])
            itens.append(f"{prefixo}{pai[1]} — {m.group(1).strip()}")
        elif m:
            itens.append(prefixo + m.group(1).strip())

    return tuple(
        item
        for i, item in enumerate(itens)
        if i not in pais_com_filhos
        and not any(termo in item.casefold() for termo in ITENS_EXCLUSIVOS_DO_GERADOR)
    )


# --------------------------------------------------------------------------- #
#                                  API pública                                 #
# --------------------------------------------------------------------------- #


def _normalizar_tipos(
    tipo_questao: str | TipoQuestao, tipo_peca: str | TipoPeca | None
) -> tuple[TipoQuestao, TipoPeca | None]:
    tipo = TipoQuestao(getattr(tipo_questao, "value", tipo_questao))
    if tipo != TipoQuestao.PECA:
        if tipo_peca:
            # Há questões reais de parecer com tipo_peca preenchido; a geração
            # o ignora (prompt_selector) e a correção faz o mesmo.
            logger.debug(f"tipo_peca={tipo_peca!r} ignorado para modalidade '{tipo.value}'")
        return tipo, None
    if not tipo_peca:
        # O prompt_selector cai em peticao_inicial em silêncio quando falta o
        # subtipo. Na correção isso trocaria a rubrica de estrutura inteira por
        # outra peça sem ninguém perceber — então é erro explícito.
        raise ValueError("tipo_questao='peca' exige tipo_peca (nenhum subtipo informado)")
    return tipo, TipoPeca(getattr(tipo_peca, "value", tipo_peca))


def _template(templates: dict[str, Any], chave: str) -> str:
    alvo = templates.get(chave)
    return str(getattr(alvo, "template", alvo) or "")


@lru_cache(maxsize=16)
def _conhecimento_cache(tipo: TipoQuestao, peca: TipoPeca | None) -> ConhecimentoModalidade:
    templates = prompt_selector.obter_prompts_completos(tipo, peca)["templates"]
    diretrizes = _extrair_diretrizes(_template(templates, "gerar_padrao_resposta"))
    rotulo = _ROTULOS_PECA[peca] if peca else _ROTULOS_MODALIDADE[tipo]

    conhecimento = ConhecimentoModalidade(
        tipo_questao=tipo.value,
        tipo_peca=peca.value if peca else None,
        rotulo=rotulo,
        diretrizes_espelho=diretrizes,
        foco_avaliacao=_extrair_foco(_template(templates, "gerar_quesitos_variaveis")),
        coerencia_temporal=_extrair_coerencia(_template(templates, "gerar_texto_apoio")),
        regras_citacao=f"{_ENQUADRAMENTO_CITACAO}\n\n{_REGRAS_DE_CITACAO}",
        checklist_estrutural=_extrair_checklist(diretrizes),
    )
    logger.debug(
        f"📚 Conhecimento de '{rotulo}': diretrizes={len(conhecimento.diretrizes_espelho)}c, "
        f"foco={len(conhecimento.foco_avaliacao)}c, "
        f"coerência={len(conhecimento.coerencia_temporal)}c, "
        f"checklist={len(conhecimento.checklist_estrutural)} itens"
    )
    return conhecimento


def conhecimento_modalidade(
    tipo_questao: str | TipoQuestao,
    tipo_peca: str | TipoPeca | None = None,
) -> ConhecimentoModalidade:
    """
    Conhecimento da modalidade, extraído dos prompts de geração (em cache).

    Raises:
        ValueError: `tipo_questao` ou `tipo_peca` inválido, ou `peca` sem
            `tipo_peca`.
    """
    return _conhecimento_cache(*_normalizar_tipos(tipo_questao, tipo_peca))


def placeholders_nao_resolvidos(texto: str) -> list[str]:
    """`{nome}` que sobreviveu no texto — deve ser sempre vazio (usado nos testes)."""
    return _RE_PLACEHOLDER.findall(texto)
