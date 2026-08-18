"""
Payloads das fontes oficiais, na forma real que elas devolvem.

Extraídos do contrato documentado em
docs/tranferencia-subjetivas/01-fontes-juridicas.md, verificado contra as APIs
em produção entre 30/07 e 09/08/2026.

Duas armadilhas de formato estão representadas aqui de propósito:

1. **XML convertido em JSON colapsa lista de um elemento.** `disps.disp` é uma
   lista de 394 itens na Lei 8.112 e um **dict simples** numa norma nunca
   alterada. Sem normalizar, a norma mais limpa é justamente a que quebra o
   parser. Ver `payload_senado_sem_alteracoes`.

2. **Revogação total ≠ revogação parcial.** O art. 8º da Lei 8.112/1990 tem o
   inciso III revogado e o caput em pleno vigor. Tratar os dois casos como um
   só faria o gate reprovar toda questão que cite o artigo.
"""

from __future__ import annotations

from typing import Any

URL_DOC = (
    "https://legis.senado.leg.br/norma/551034?urn=urn:lex:br:federal:lei:1990-12-11;8112"
)


def _documento(disps: Any) -> dict[str, Any]:
    return {
        "DetalheDocumento": {
            "documentos": {
                "documento": {
                    "id": "551034",
                    "identificacao": {
                        "tipo": "LEI",
                        "numero": "8112",
                        "ano": "1990",
                        "normaNome": "Lei nº 8.112, de 11 de dezembro de 1990",
                        "dataassinatura": "1990-12-11",
                        "apelido": "Regime Jurídico Único, Estatuto do Servidor",
                        "urlDocumento": URL_DOC,
                    },
                    "ementa": (
                        "Dispõe sobre o regime jurídico dos servidores públicos civis "
                        "da União, das autarquias e das fundações públicas federais."
                    ),
                    "indexacao": {"frase": ["Servidor público", "Regime jurídico"]},
                    "classes": {"classe": "Administração Pública"},
                    "disps": disps,
                }
            }
        }
    }


def payload_senado_artigo_revogado() -> dict[str, Any]:
    """Art. 37 revogado por inteiro — o escopo do dispositivo é o artigo."""
    return _documento(
        {
            "disp": [
                {
                    "nomeDispositivo": "Art. 37 [Lei nº 8.112 de 1990]",
                    "refs": {
                        "ref": {
                            "comentario": "Revogação",
                            "dispositivo": "Lei nº 9.527 de 1997, Art. 3",
                        }
                    },
                }
            ]
        }
    )


def payload_senado_revogacao_parcial() -> dict[str, Any]:
    """
    Art. 8º com o inciso III revogado e o caput vigente — o caso real da Lei
    8.112 que o documento de transferência usa como exemplo.
    """
    return _documento(
        {
            "disp": [
                {
                    "nomeDispositivo": "Art. 8, caput, Inciso 3 [Lei nº 8.112 de 1990]",
                    "refs": {
                        "ref": {
                            "comentario": "Revogação",
                            "dispositivo": "Lei nº 9.527 de 1997, Art. 3",
                        }
                    },
                }
            ]
        }
    )


def payload_senado_sem_alteracoes() -> dict[str, Any]:
    """
    Norma nunca alterada: `disps` vem como **dict simples**, não lista.

    É a armadilha do XML→JSON. A norma mais limpa é a que quebra o parser
    ingênuo.
    """
    return _documento({"disp": {"nomeDispositivo": "", "refs": {}}})


HTML_PLANALTO = (
    "<html><head><style>.x{}</style></head><body>"
    "<script>var a=1;</script>"
    "<p>Art. 36&ordm; Outro artigo qualquer, que n&atilde;o deve ser devolvido.</p>"
    "<p>Art. 37&ordm; A investidura em cargo p&uacute;blico depende de "
    "aprova&ccedil;&atilde;o pr&eacute;via em concurso p&uacute;blico de provas ou de "
    "provas e t&iacute;tulos, na forma prevista em lei.</p>"
    "<p>Art. 38&ordm; Mais um artigo posterior.</p>"
    + "<p>preenchimento para passar do m&iacute;nimo de palavras. </p>" * 120
    + "</body></html>"
).encode("latin-1", errors="replace")
