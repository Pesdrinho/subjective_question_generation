"""
Isolamento do cache de fontes durante os testes.

Os clientes de fonte oficial gravam cada resposta em disco
(`RESEARCH_CACHE_DIR`, padrão `.cache/research`). O cache é obrigatório em
produção — o plano gratuito da jurisprudencias.ai dá 5 buscas por dia —, mas
em teste ele é uma armadilha séria:

- um teste que mocka uma resposta **grava** esse payload no disco;
- o teste seguinte, com outro mock, recebe o payload do primeiro sem tocar a
  rede, e a asserção passa ou falha pelo motivo errado;
- pior: o cache sobrevive à sessão e contamina execuções reais.

Foi exatamente o que aconteceu ao portar o Senado: um mock de forma incorreta
foi gravado e passou a ser servido a todos os testes seguintes, que então
falhavam sem que o mock certo fosse sequer consultado.

A fixture é `autouse` de propósito. Depender de lembrar de pedi-la em cada
teste reproduz o problema no primeiro esquecimento.
"""

from __future__ import annotations

import pytest


@pytest.fixture(autouse=True)
def cache_de_fontes_isolado(tmp_path, monkeypatch):
    """Aponta o cache das fontes para um diretório novo a cada teste."""
    from subjective_question_generation.research.sources import base

    destino = tmp_path / "cache-fontes"
    destino.mkdir()
    monkeypatch.setattr(base, "CACHE_DIR", destino)
    return destino


@pytest.fixture(autouse=True)
def sem_espera_de_retry(monkeypatch):
    """
    Anula o backoff entre tentativas.

    O cliente base espera 0,5 s, 1 s e 2 s entre as três tentativas. É o
    comportamento certo contra uma API instável e **não deve mudar em
    produção** — mas num teste que simula 503 ele custa 3,5 s por fonte, e os
    cenários de degradação simulam falha de propósito.

    O que se quer verificar é quantas tentativas acontecem e como a falha é
    reportada, não que o `sleep` funciona.
    """
    from subjective_question_generation.research.sources import base

    async def sem_espera(_segundos: float) -> None:
        return None

    monkeypatch.setattr(base.FonteOficial, "_esperar", staticmethod(sem_espera))
