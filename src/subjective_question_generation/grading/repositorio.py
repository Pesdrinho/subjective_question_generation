"""
Repositório de questões geradas, indexado por `id_questao`, em arquivo.

A correção recebe só o `id_questao` e precisa do espelho completo (padrão de
resposta + quesitos). O Supabase está fora do ar, e a decisão foi usar o volume
persistente que a produção já monta em `/app/outputs` — sobrevive a redeploy
sem depender de serviço externo.

Dois lugares, nesta ordem:

1. `QUESTOES_DIR` (padrão `outputs/questoes`): um arquivo por questão,
   `<id_questao>.json`, só com a questão. Leitura direta pelo nome, O(1).
2. `OUTPUTS_DIR` (padrão `outputs`): os `questao_output_<timestamp>.json` que o
   fluxo sempre gravou, indexados por varredura. É o legado — as questões
   geradas antes deste módulo. Ao achar uma ali, ela é copiada para o primeiro
   lugar (migração preguiçosa), e a próxima leitura não varre mais nada.

Os caminhos são relativos ao diretório de trabalho, como o `outputs/` do fluxo
já é; em produção o cwd é `/app`.
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import tempfile
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from loguru import logger
from pydantic import ValidationError

from ..models.schemas import QuestaoJuridica

_ID_VALIDO = re.compile(r"^[A-Za-z0-9_\-]{1,128}$")
_PADRAO_LEGADO = "questao_output_*.json"
_TAMANHO_RESUMO_PERGUNTA = 200


def diretorio_questoes() -> Path:
    """Lido a cada chamada para que testes e deploy possam trocar por env."""
    return Path(os.getenv("QUESTOES_DIR", "outputs/questoes"))


def diretorio_legado() -> Path:
    return Path(os.getenv("OUTPUTS_DIR", "outputs"))


def validar_id_questao(id_questao: str) -> str:
    """
    Garante que o id serve como nome de arquivo sem escapar do diretório.

    Regex estrita em vez de sanitizar: sanitizar faria `../x` e `x` apontarem
    para o mesmo arquivo, e um id que não bate com o que foi gerado é erro do
    cliente, não algo a consertar em silêncio.

    Raises:
        ValueError: id vazio, longo demais ou com caractere fora de [A-Za-z0-9_-].
    """
    if not isinstance(id_questao, str) or not _ID_VALIDO.fullmatch(id_questao):
        raise ValueError(
            "id_questao inválido: use só letras, números, '_' e '-' (até 128 caracteres)."
        )
    return id_questao


# --------------------------------------------------------------------------- #
#                                   Gravação                                   #
# --------------------------------------------------------------------------- #


def _escrever_json_atomico(destino: Path, dados: dict[str, Any]) -> None:
    """
    Temporário no mesmo diretório + `os.replace`.

    Quem lê nunca vê arquivo pela metade: o `replace` é atômico dentro do mesmo
    sistema de arquivos — por isso o temporário fica ao lado do destino, e não
    em `/tmp`, que pode ser outro volume.
    """
    destino.parent.mkdir(parents=True, exist_ok=True)
    descritor, temporario = tempfile.mkstemp(
        dir=destino.parent, prefix=f".{destino.stem}.", suffix=".tmp"
    )
    try:
        with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
            json.dump(dados, arquivo, ensure_ascii=False, indent=2)
            arquivo.flush()
            os.fsync(arquivo.fileno())
        os.replace(temporario, destino)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporario)
        raise


def salvar_questao(questao: QuestaoJuridica | dict[str, Any]) -> Path:
    """
    Grava a questão em `<QUESTOES_DIR>/<id_questao>.json`.

    Valida antes de gravar (dict incluso): questão que não passa no
    `QuestaoJuridica` não poderia ser lida de volta, e o erro apareceria só na
    hora de corrigir — longe de quem o causou.

    Levanta em qualquer falha; quem chama (o fluxo de geração) decide se engole.

    Raises:
        ValueError: id inválido ou questão fora do schema (`ValidationError`).
        OSError: falha de disco.
    """
    if not isinstance(questao, QuestaoJuridica):
        questao = QuestaoJuridica.model_validate(questao)
    id_questao = validar_id_questao(questao.id_questao)
    destino = diretorio_questoes() / f"{id_questao}.json"
    _escrever_json_atomico(destino, questao.model_dump(mode="json"))
    logger.info(f"💾 Questão {id_questao} salva no repositório: {destino}")
    return destino


# --------------------------------------------------------------------------- #
#                               Índice do legado                               #
# --------------------------------------------------------------------------- #


@dataclass
class _IndiceLegado:
    """id_questao → arquivo legado, com a assinatura do diretório que o gerou."""

    diretorio: Path | None = None
    mtime_ns: int | None = None
    caminhos: dict[str, Path] = field(default_factory=dict)


_indice = _IndiceLegado()
_trava_indice = threading.Lock()


def _ler_json(caminho: Path) -> dict[str, Any] | None:
    """JSON de objeto, ou None com warning — arquivo ruim não derruba a busca."""
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            dados = json.load(arquivo)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        logger.warning(f"Arquivo de questão ilegível, ignorado: {caminho} ({type(exc).__name__})")
        return None
    if not isinstance(dados, dict):
        logger.warning(f"Arquivo de questão sem objeto JSON na raiz, ignorado: {caminho}")
        return None
    return dados


def _questao_do_legado(dados: dict[str, Any]) -> dict[str, Any] | None:
    questao = dados.get("questao_juridica")
    return questao if isinstance(questao, dict) else None


def _varrer_legado(diretorio: Path) -> dict[str, Path]:
    """
    Lê cada `questao_output_*.json` para extrair o id.

    Ordem crescente de nome, que é ordem de timestamp: se um id aparecer em dois
    arquivos, vence o mais recente.
    """
    caminhos: dict[str, Path] = {}
    for caminho in sorted(diretorio.glob(_PADRAO_LEGADO)):
        dados = _ler_json(caminho)
        questao = _questao_do_legado(dados) if dados else None
        id_questao = questao.get("id_questao") if questao else None
        if isinstance(id_questao, str) and _ID_VALIDO.fullmatch(id_questao):
            caminhos[id_questao] = caminho
    return caminhos


def _mtime_ns(diretorio: Path) -> int | None:
    try:
        return diretorio.stat().st_mtime_ns
    except OSError:
        return None


def _indice_legado(id_procurado: str | None = None) -> dict[str, Path]:
    """
    Índice do legado, reconstruído só quando necessário.

    Reconstrói se o diretório mudou (outro caminho, ou mtime diferente — criar
    ou apagar arquivo muda o mtime do diretório) ou se o id procurado não está
    no índice, porque o mtime tem granularidade grosseira em alguns sistemas de
    arquivos e um arquivo recém-criado pode não tê-lo alterado. No máximo uma
    reconstrução por chamada: id que não existe custa uma varredura, não um laço.

    A trava serializa a reconstrução; sem ela, duas correções simultâneas
    varreriam o diretório duas vezes e uma sobrescreveria o índice da outra.
    """
    diretorio = diretorio_legado()
    with _trava_indice:
        mtime = _mtime_ns(diretorio)
        desatualizado = _indice.diretorio != diretorio or _indice.mtime_ns != mtime
        ausente = id_procurado is not None and id_procurado not in _indice.caminhos
        if desatualizado or ausente:
            _indice.caminhos = _varrer_legado(diretorio) if mtime is not None else {}
            _indice.diretorio = diretorio
            _indice.mtime_ns = mtime
            logger.debug(
                f"Índice de questões legadas reconstruído: {len(_indice.caminhos)} em {diretorio}"
            )
        return dict(_indice.caminhos)


def limpar_cache() -> None:
    """Esquece o índice do legado. Para testes."""
    with _trava_indice:
        _indice.diretorio = None
        _indice.mtime_ns = None
        _indice.caminhos = {}


# --------------------------------------------------------------------------- #
#                                    Leitura                                   #
# --------------------------------------------------------------------------- #


def _validar(dados: dict[str, Any], caminho: Path, id_questao: str) -> QuestaoJuridica | None:
    try:
        questao = QuestaoJuridica.model_validate(dados)
    except ValidationError as exc:
        logger.warning(f"Questão fora do schema, ignorada: {caminho} ({exc.error_count()} erros)")
        return None
    if questao.id_questao != id_questao:
        # Arquivo renomeado à mão ou copiado: não corrigir contra a questão errada.
        logger.warning(
            f"Arquivo {caminho} contém a questão {questao.id_questao}, não {id_questao}; ignorado"
        )
        return None
    return questao


def obter_questao(id_questao: str) -> QuestaoJuridica | None:
    """
    Busca a questão pelo id: repositório primeiro, legado depois.

    Arquivo corrompido ou fora do schema gera warning e a busca segue para o
    próximo candidato — um arquivo ruim no volume não pode tornar a questão
    inencontrável se existe outra cópia boa.

    Returns:
        A questão, ou None se não existir em lugar nenhum.

    Raises:
        ValueError: id inválido (ver `validar_id_questao`).
    """
    validar_id_questao(id_questao)

    caminho = diretorio_questoes() / f"{id_questao}.json"
    if caminho.is_file():
        dados = _ler_json(caminho)
        questao = _validar(dados, caminho, id_questao) if dados else None
        if questao is not None:
            return questao

    caminho_legado = _indice_legado(id_questao).get(id_questao)
    if caminho_legado is None:
        return None
    dados = _ler_json(caminho_legado)
    questao_bruta = _questao_do_legado(dados) if dados else None
    questao = _validar(questao_bruta, caminho_legado, id_questao) if questao_bruta else None
    if questao is None:
        return None

    try:
        salvar_questao(questao)
    except Exception as exc:
        # A questão já foi encontrada; não migrar só custa uma varredura na
        # próxima vez. Falhar a correção por isso seria trocar o certo pelo ótimo.
        logger.warning(f"Migração da questão {id_questao} para o repositório falhou: {exc}")
    return questao


# --------------------------------------------------------------------------- #
#                                   Listagem                                   #
# --------------------------------------------------------------------------- #


def _resumo(questao: dict[str, Any]) -> dict[str, Any] | None:
    """
    Resumo tolerante, sem validar a questão inteira.

    Validar 120 questões completas a cada GET só para mostrar uma tabela no
    Swagger é desperdício; o que precisa estar certo aqui é o id, porque é ele
    que o usuário copia para a correção.
    """
    id_questao = questao.get("id_questao")
    if not isinstance(id_questao, str) or not _ID_VALIDO.fullmatch(id_questao):
        return None
    perguntas = questao.get("perguntas")
    primeira = perguntas[0] if isinstance(perguntas, list) and perguntas else ""
    primeira = primeira if isinstance(primeira, str) else str(primeira)
    if len(primeira) > _TAMANHO_RESUMO_PERGUNTA:
        primeira = primeira[: _TAMANHO_RESUMO_PERGUNTA - 1].rstrip() + "…"
    timestamp = questao.get("timestamp_criacao")
    return {
        "id_questao": id_questao,
        "disciplina": questao.get("disciplina"),
        "tipo_questao": questao.get("tipo_questao"),
        "tipo_peca": questao.get("tipo_peca"),
        "timestamp_criacao": timestamp if isinstance(timestamp, int) else 0,
        "primeira_pergunta": primeira,
    }


def listar_questoes(
    limite: int = 50,
    disciplina: str | None = None,
    tipo_questao: str | None = None,
) -> list[dict[str, Any]]:
    """
    Resumo das questões disponíveis para correção, mais recentes primeiro.

    Une repositório e legado sem duplicar id (o repositório prevalece: é a cópia
    canônica). Os filtros comparam sem diferenciar maiúsculas.

    Lê os arquivos a cada chamada — é rota de apoio a teste manual, não caminho
    quente; um cache aqui seria mais um lugar para ficar desatualizado.
    """
    if limite <= 0:
        return []
    resumos: dict[str, dict[str, Any]] = {}

    diretorio = diretorio_questoes()
    if diretorio.is_dir():
        for caminho in diretorio.glob("*.json"):
            dados = _ler_json(caminho)
            resumo = _resumo(dados) if dados else None
            if resumo:
                resumos[resumo["id_questao"]] = resumo

    for caminho in _indice_legado().values():
        dados = _ler_json(caminho)
        questao = _questao_do_legado(dados) if dados else None
        resumo = _resumo(questao) if questao else None
        if resumo and resumo["id_questao"] not in resumos:
            resumos[resumo["id_questao"]] = resumo

    def _casa(valor: Any, filtro: str | None) -> bool:
        return filtro is None or (isinstance(valor, str) and valor.casefold() == filtro.casefold())

    filtrados = [
        r
        for r in resumos.values()
        if _casa(r["disciplina"], disciplina) and _casa(r["tipo_questao"], tipo_questao)
    ]
    filtrados.sort(key=lambda r: (r["timestamp_criacao"], r["id_questao"]), reverse=True)
    return filtrados[:limite]
