"""
Testes da extração da resposta do aluno e da conferência de trechos.

A extração tem um requisito que não é cosmético: a numeração de linhas que o
corretor lê é a mesma em que o código confere as citações. Um desvio de uma
linha aqui vira apontamento marcado como "trecho não verificado" lá na frente,
sem que nada pareça quebrado.

PDF e DOCX são gerados em memória. O PDF é escrito à mão (content stream com
Helvetica) porque o `pypdf` não sabe compor texto e não vale uma dependência só
para teste.
"""

from __future__ import annotations

import io
import zipfile

import docx
import pytest

from subjective_question_generation.grading.extracao import (
    ErroExtracao,
    extrair_resposta,
    localizar_trecho,
)
from subjective_question_generation.grading.models import FormatoArquivo

pytestmark = pytest.mark.unit


# --------------------------------------------------------------------------- #
#                                  Geradores                                   #
# --------------------------------------------------------------------------- #


def _escapar_pdf(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _pdf(paginas: list[list[str]]) -> bytes:
    """
    PDF mínimo e válido, uma página por item, com tabela xref correta.

    Texto em Latin-1 (WinAnsiEncoding), que é o que a Helvetica padrão aceita —
    suficiente para acentos do português.
    """
    n = len(paginas)
    id_fonte = 3 + 2 * n
    objetos: dict[int, bytes] = {
        1: b"<< /Type /Catalog /Pages 2 0 R >>",
        2: (
            "<< /Type /Pages /Kids ["
            + " ".join(f"{3 + 2 * i} 0 R" for i in range(n))
            + f"] /Count {n} >>"
        ).encode(),
        id_fonte: (
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
        ),
    }
    for i, linhas in enumerate(paginas):
        id_pagina, id_conteudo = 3 + 2 * i, 4 + 2 * i
        comandos = ["BT", "/F1 12 Tf", "14 TL", "72 720 Td"]
        for linha in linhas:
            comandos += [f"({_escapar_pdf(linha)}) Tj", "T*"]
        comandos.append("ET")
        fluxo = "\n".join(comandos).encode("latin-1")
        objetos[id_pagina] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 {id_fonte} 0 R >> >> "
            f"/Contents {id_conteudo} 0 R >>"
        ).encode()
        objetos[id_conteudo] = (
            f"<< /Length {len(fluxo)} >>\nstream\n".encode() + fluxo + b"\nendstream"
        )

    saida = bytearray(b"%PDF-1.4\n")
    deslocamentos: dict[int, int] = {}
    for numero in sorted(objetos):
        deslocamentos[numero] = len(saida)
        saida += f"{numero} 0 obj\n".encode() + objetos[numero] + b"\nendobj\n"
    inicio_xref = len(saida)
    total = max(objetos) + 1
    saida += f"xref\n0 {total}\n0000000000 65535 f \n".encode()
    for numero in range(1, total):
        saida += f"{deslocamentos[numero]:010d} 00000 n \n".encode()
    saida += f"trailer\n<< /Size {total} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n".encode()
    return bytes(saida)


def _docx(paragrafos: list[str], tabela: list[list[str]] | None = None) -> bytes:
    documento = docx.Document()
    for paragrafo in paragrafos:
        documento.add_paragraph(paragrafo)
    if tabela:
        t = documento.add_table(rows=len(tabela), cols=len(tabela[0]))
        for i, linha in enumerate(tabela):
            for j, valor in enumerate(linha):
                t.cell(i, j).text = valor
    buffer = io.BytesIO()
    documento.save(buffer)
    return buffer.getvalue()


PARAGRAFO_LONGO = (
    "A responsabilidade civil do Estado por atos comissivos é objetiva, nos termos "
    "do artigo 37, parágrafo sexto, da Constituição Federal de 1988."
)


# --------------------------------------------------------------------------- #
#                                      TXT                                     #
# --------------------------------------------------------------------------- #


class TestTexto:
    def test_txt_cp1252(self):
        conteudo = "Ação de improbidade.\r\nPrescrição quinquenal.".encode("cp1252")
        r = extrair_resposta(conteudo, "resposta.txt", "text/plain")
        assert r.formato == FormatoArquivo.TXT
        assert r.linhas == ["Ação de improbidade.", "Prescrição quinquenal."]
        assert r.nome_arquivo == "resposta.txt"

    def test_txt_utf8_com_bom(self):
        conteudo = "\ufeffExecução fiscal".encode()
        assert extrair_resposta(conteudo, "r.txt").texto == "Execução fiscal"

    def test_md_tratado_como_txt(self):
        r = extrair_resposta(b"# Titulo\n\nCorpo", "resposta.md")
        assert r.formato == FormatoArquivo.TXT

    def test_txt_sem_extensao_com_content_type_generico(self):
        r = extrair_resposta(b"Texto simples", "resposta", "application/octet-stream")
        assert r.formato == FormatoArquivo.TXT

    def test_nome_com_caminho_vira_so_o_nome(self):
        r = extrair_resposta(b"Texto qualquer", "C:\\fakepath\\minha resposta.txt")
        assert r.nome_arquivo == "minha resposta.txt"

    def test_campo_texto(self):
        r = extrair_resposta(None, None, texto="Resposta digitada no formulário.")
        assert r.formato == FormatoArquivo.TEXTO
        assert r.nome_arquivo is None

    def test_campo_texto_em_branco_conta_como_ausente(self):
        r = extrair_resposta(b"Do arquivo", "r.txt", texto="   ")
        assert r.texto == "Do arquivo"


# --------------------------------------------------------------------------- #
#                         Normalização e numeração                             #
# --------------------------------------------------------------------------- #


class TestNormalizacao:
    def test_numeracao_com_tres_digitos_e_linha_vazia_sem_espaco(self):
        r = extrair_resposta(None, None, texto="Um\n\nDois")
        assert r.texto_numerado == "L001| Um\nL002|\nL003| Dois"

    def test_numeracao_com_quatro_digitos_a_partir_de_mil_linhas(self):
        texto = "\n".join(f"linha {i}" for i in range(1, 1001))
        r = extrair_resposta(None, None, texto=texto)
        numerado = r.texto_numerado.split("\n")
        assert numerado[0] == "L0001| linha 1"
        assert numerado[-1] == "L1000| linha 1000"

    def test_colapsa_tres_ou_mais_linhas_em_branco_em_uma(self):
        r = extrair_resposta(None, None, texto="A\n\n\n\nB\n\n\n\n\n\nC")
        assert r.linhas == ["A", "", "B", "", "C"]

    def test_duas_linhas_em_branco_sao_preservadas(self):
        r = extrair_resposta(None, None, texto="A\n\n\nB")
        assert r.linhas == ["A", "", "", "B"]

    def test_quebras_tabs_controle_e_espacos_a_direita(self):
        r = extrair_resposta(None, None, texto="  Um\tdois   \r\ntrês\x07\rquatro\x00")
        assert r.linhas == ["  Um dois", "três", "quatro"]

    def test_nfc(self):
        decomposto = "Execuc\u0327a\u0303o"
        r = extrair_resposta(None, None, texto=decomposto)
        assert r.texto == "Execução"

    def test_linhas_em_branco_nas_bordas_sao_removidas(self):
        r = extrair_resposta(None, None, texto="\n\n  \nCorpo\n\n\n")
        assert r.linhas == ["Corpo"]

    def test_contagens(self):
        r = extrair_resposta(None, None, texto="Primeiro parágrafo,\nainda ele.\n\nSegundo.")
        assert r.total_linhas == 3
        assert r.total_paragrafos == 2
        assert r.total_palavras == 5

    def test_sem_linha_vazia_cada_linha_e_um_paragrafo(self):
        r = extrair_resposta(None, None, texto="Um.\nDois.\nTrês.")
        assert r.total_paragrafos == 3


# --------------------------------------------------------------------------- #
#                                    DOCX                                      #
# --------------------------------------------------------------------------- #


class TestDocx:
    def test_paragrafos_viram_linhas(self):
        r = extrair_resposta(_docx(["Excelentíssimo Senhor", "", "Dos fatos"]), "peca.docx")
        assert r.formato == FormatoArquivo.DOCX
        assert r.linhas == ["Excelentíssimo Senhor", "", "Dos fatos"]

    def test_tabela_extraida_na_ordem_do_corpo(self):
        conteudo = _docx(["Antes da tabela"], tabela=[["Pedido", "Valor"], ["Danos", "R$ 10"]])
        r = extrair_resposta(conteudo, "peca.docx")
        assert r.linhas == ["Antes da tabela", "Pedido | Valor", "Danos | R$ 10"]

    def test_detectado_por_assinatura_mesmo_sem_extensao(self):
        r = extrair_resposta(_docx(["Conteúdo"]), "arquivo", "application/octet-stream")
        assert r.formato == FormatoArquivo.DOCX

    def test_zip_que_nao_e_docx_e_recusado(self):
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w") as z:
            z.writestr("qualquer.txt", "x")
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(buffer.getvalue(), "planilha.xlsx")
        assert exc.value.status_code == 415

    def test_docx_vazio_e_erro(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(_docx(["", "   "]), "vazio.docx")
        assert exc.value.status_code == 400


# --------------------------------------------------------------------------- #
#                                     PDF                                      #
# --------------------------------------------------------------------------- #


class TestPdf:
    def test_pdf_com_texto(self):
        conteudo = _pdf([[PARAGRAFO_LONGO, "Conclusão: procedência do pedido."]])
        r = extrair_resposta(conteudo, "resposta.pdf", "application/pdf")
        assert r.formato == FormatoArquivo.PDF
        assert "responsabilidade civil do Estado" in r.texto
        assert "Conclusão: procedência do pedido." in r.linhas
        assert r.avisos == []

    def test_pdf_com_varias_paginas(self):
        conteudo = _pdf([[PARAGRAFO_LONGO], ["Segunda página: " + PARAGRAFO_LONGO]])
        r = extrair_resposta(conteudo, "resposta.pdf")
        assert r.texto.index("Segunda página") > r.texto.index("responsabilidade")

    def test_pdf_sem_texto_e_erro(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(_pdf([[]]), "digitalizado.pdf")
        assert exc.value.status_code == 400
        assert "OCR" in str(exc.value)

    def test_pdf_com_pouco_texto_gera_aviso(self):
        r = extrair_resposta(_pdf([["Pág. 1"], [], []]), "digitalizado.pdf")
        assert any("digitalizado" in aviso for aviso in r.avisos)

    def test_pdf_com_extensao_trocada_e_lido_como_pdf(self):
        r = extrair_resposta(_pdf([[PARAGRAFO_LONGO]]), "resposta.txt", "text/plain")
        assert r.formato == FormatoArquivo.PDF

    def test_pdf_corrompido_e_erro_400(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(b"%PDF-1.4\nlixo sem estrutura", "quebrado.pdf")
        assert exc.value.status_code == 400


# --------------------------------------------------------------------------- #
#                           Formato, presença e limites                        #
# --------------------------------------------------------------------------- #


class TestErros:
    def test_extensao_nao_suportada_e_415(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(b"{\\rtf1 texto}", "resposta.rtf")
        assert exc.value.status_code == 415

    def test_doc_antigo_pede_docx_ou_pdf(self):
        conteudo = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(conteudo, "resposta.doc")
        assert exc.value.status_code == 415
        assert ".docx" in str(exc.value)

    def test_binario_sem_extensao_e_415(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(b"\x89PNG\r\n\x1a\n\x00\x00", "imagem", "image/png")
        assert exc.value.status_code == 415

    def test_tamanho_excedido_e_413(self, monkeypatch):
        monkeypatch.setenv("CORRECAO_MAX_BYTES", "100")
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(b"a" * 101, "grande.txt")
        assert exc.value.status_code == 413

    def test_texto_acima_do_limite_de_caracteres_e_413(self, monkeypatch):
        monkeypatch.setenv("CORRECAO_MAX_CHARS", "50")
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(None, None, texto="palavra " * 20)
        assert exc.value.status_code == 413

    def test_limite_invalido_no_ambiente_cai_no_padrao(self, monkeypatch):
        monkeypatch.setenv("CORRECAO_MAX_BYTES", "dez megas")
        assert extrair_resposta(b"Texto curto", "r.txt").texto == "Texto curto"

    def test_texto_e_arquivo_juntos_e_erro(self):
        with pytest.raises(ErroExtracao) as exc:
            extrair_resposta(b"arquivo", "r.txt", texto="campo")
        assert exc.value.status_code == 400
        assert "não os dois" in str(exc.value)

    def test_nenhuma_resposta_e_erro(self):
        with pytest.raises(ErroExtracao):
            extrair_resposta(None, None)

    def test_arquivo_vazio_e_erro(self):
        with pytest.raises(ErroExtracao):
            extrair_resposta(b"", "vazio.txt")

    def test_texto_so_com_brancos_e_erro(self):
        with pytest.raises(ErroExtracao):
            extrair_resposta(b" \n\t\n  ", "brancos.txt")

    def test_erro_e_value_error(self):
        assert issubclass(ErroExtracao, ValueError)


# --------------------------------------------------------------------------- #
#                              localizar_trecho                                #
# --------------------------------------------------------------------------- #

LINHAS = [
    "A responsabilidade civil do Estado é objetiva,",
    "nos termos do art. 37, § 6º, da Constituição Federal.",
    "",
    "Assim, cabe ação regressiva contra o agente público",
    "quando houver dolo ou culpa.",
]


class TestLocalizarTrecho:
    def test_trecho_em_uma_linha(self):
        assert localizar_trecho("cabe ação regressiva contra o agente", LINHAS) == [4]

    def test_trecho_atravessando_quebra_de_linha(self):
        trecho = "do Estado é objetiva, nos termos do art. 37"
        assert localizar_trecho(trecho, LINHAS) == [1, 2]

    def test_trecho_atravessando_linha_vazia(self):
        trecho = "da Constituição Federal. Assim, cabe ação"
        assert localizar_trecho(trecho, LINHAS) == [2, 4]

    def test_acento_caixa_e_espacos_diferentes(self):
        trecho = "  RESPONSABILIDADE   civil do estado e OBJETIVA "
        assert localizar_trecho(trecho, LINHAS) == [1]

    def test_pontuacao_e_aspas_nas_bordas(self):
        assert localizar_trecho("“quando houver dolo ou culpa.”", LINHAS) == [5]

    def test_prefixo_do_texto_numerado_copiado_junto(self):
        assert localizar_trecho("L005| quando houver dolo ou culpa", LINHAS) == [5]

    def test_reticencias_com_fragmentos_em_ordem(self):
        trecho = "A responsabilidade civil do Estado ... cabe ação regressiva contra"
        assert localizar_trecho(trecho, LINHAS) == [1, 4]

    def test_reticencias_unicode(self):
        trecho = "responsabilidade civil do Estado… da Constituição Federal"
        assert localizar_trecho(trecho, LINHAS) == [1, 2]

    def test_reticencias_fora_de_ordem_nao_encontra(self):
        trecho = "cabe ação regressiva contra ... responsabilidade civil do Estado"
        assert localizar_trecho(trecho, LINHAS) == []

    def test_reticencias_ancoram_no_fragmento_mais_proximo(self):
        linhas = [
            "o ente público responde objetivamente",
            "texto intermediário sem relação",
            "o ente público responde objetivamente",
            "pelos danos causados a terceiros",
        ]
        trecho = "o ente público responde ... pelos danos causados"
        assert localizar_trecho(trecho, linhas) == [3, 4]

    def test_reticencias_ignora_fragmento_curto(self):
        # "art." tem menos de 12 caracteres e não precisa ser encontrado.
        trecho = "xyz ... nos termos do art. 37, § 6º"
        assert localizar_trecho(trecho, LINHAS) == [2]

    def test_reticencias_com_fragmento_longo_ausente(self):
        trecho = "responsabilidade civil ... frase que não existe em lugar nenhum"
        assert localizar_trecho(trecho, LINHAS) == []

    def test_trecho_inexistente(self):
        assert localizar_trecho("a responsabilidade é subjetiva", LINHAS) == []

    def test_trecho_curto_demais(self):
        assert localizar_trecho("art. 37", LINHAS) == []
        assert localizar_trecho("", LINHAS) == []
        assert localizar_trecho("...", LINHAS) == []

    def test_varias_ocorrencias_devolvem_todas_as_linhas(self):
        linhas = ["o agente público agiu", "outra coisa", "o agente público omitiu"]
        assert localizar_trecho("o agente público", linhas) == [1, 3]

    def test_integra_com_a_extracao(self):
        r = extrair_resposta(
            _docx(["Primeiro parágrafo.", "", "Conclusão da peça processual."]), "r.docx"
        )
        assert localizar_trecho("conclusao da peca processual", r.linhas) == [3]
