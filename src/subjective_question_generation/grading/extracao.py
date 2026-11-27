"""
Extração do texto da resposta do aluno: arquivo (txt, pdf, docx) ou campo de
formulário.

Tudo aqui serve a uma exigência do corretor: **apontamento cita linha**. O texto
que o modelo lê (`texto_numerado`) e as linhas em que o código confere as
citações (`linhas`) precisam ser exatamente os mesmos. Por isso a normalização
preserva as quebras de linha, e as linhas vazias contam na numeração — é o que
mantém o "L012" do apontamento apontando para onde o aluno enxerga a linha 12.

Os limites de tamanho (`CORRECAO_MAX_BYTES`, `CORRECAO_MAX_CHARS`) protegem
memória e custo: cada caractere da resposta vai para o prompt de cada quesito.

`ErroExtracao` carrega `status_code` porque a API devolve a mensagem direto ao
usuário: 400 (conteúdo inválido), 413 (grande demais), 415 (formato).
"""

from __future__ import annotations

import codecs
import io
import os
import re
import unicodedata
import zipfile
from functools import lru_cache

from docx import Document as abrir_docx
from docx.table import Table
from loguru import logger
from pypdf import PasswordType, PdfReader

from .models import FormatoArquivo, RespostaExtraida

MAX_BYTES_PADRAO = 10 * 1024 * 1024
MAX_CHARS_PADRAO = 60_000

# Um .docx é um zip: 10 MB compactados podem inflar para gigabytes (zip bomb).
# O limite é sobre o tamanho descompactado declarado no índice do zip; o
# `zipfile` não entrega de um membro mais bytes do que o índice declara.
_MAX_DOCX_DESCOMPACTADO = 100 * 1024 * 1024

# Abaixo disso, por página, o PDF quase certamente é imagem escaneada: uma
# página manuscrita digitalizada rende zero ou um punhado de caracteres de
# cabeçalho/rodapé, nunca um parágrafo.
_MIN_CHARS_POR_PAGINA = 50

_ASSINATURA_OLE = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # .doc binário (Word 97-2003)
_ASSINATURA_ZIP = b"PK\x03\x04"

_EXTENSOES: dict[str, FormatoArquivo] = {
    ".txt": FormatoArquivo.TXT,
    ".md": FormatoArquivo.TXT,
    ".pdf": FormatoArquivo.PDF,
    ".docx": FormatoArquivo.DOCX,
}
_CONTENT_TYPES: dict[str, FormatoArquivo] = {
    "text/plain": FormatoArquivo.TXT,
    "text/markdown": FormatoArquivo.TXT,
    "text/x-markdown": FormatoArquivo.TXT,
    "application/pdf": FormatoArquivo.PDF,
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": (
        FormatoArquivo.DOCX
    ),
}
# Content-types que não dizem nada: só nesses casos vale farejar se é texto.
_CONTENT_TYPES_GENERICOS = {"", "application/octet-stream", "binary/octet-stream"}

_MSG_DOC = (
    "Arquivo .doc (formato antigo do Word) não é suportado. Abra no Word e salve "
    "como .docx ou .pdf, ou cole o texto no campo 'texto'."
)
_MSG_FORMATO = (
    "Formato de arquivo não suportado. Envie .txt, .md, .pdf ou .docx, ou cole o "
    "texto no campo 'texto'."
)


class ErroExtracao(ValueError):
    """
    Falha ao obter o texto da resposta, com mensagem pronta para o usuário.

    Subclasse de `ValueError` para que quem já trata entrada inválida genérica
    continue funcionando; o `status_code` permite à API distinguir "arquivo
    grande demais" (413) de "formato errado" (415) sem parsear a mensagem.
    """

    def __init__(self, mensagem: str, status_code: int = 400) -> None:
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status_code = status_code


# --------------------------------------------------------------------------- #
#                                    Limites                                   #
# --------------------------------------------------------------------------- #


def _limite_env(nome: str, padrao: int) -> int:
    """Lê um limite inteiro positivo do ambiente; valor inválido cai no padrão."""
    bruto = os.getenv(nome)
    if not bruto:
        return padrao
    try:
        valor = int(bruto)
    except ValueError:
        logger.warning(f"{nome}={bruto!r} não é inteiro; usando o padrão {padrao}")
        return padrao
    if valor <= 0:
        logger.warning(f"{nome}={valor} não é positivo; usando o padrão {padrao}")
        return padrao
    return valor


def max_bytes_arquivo() -> int:
    """
    Tamanho máximo do arquivo enviado, em bytes.

    Lido a cada chamada (e não fixado na importação) para que o ajuste por
    variável de ambiente valha sem reiniciar módulo — e para que a API possa
    ler o upload só até `max_bytes_arquivo() + 1` bytes.
    """
    return _limite_env("CORRECAO_MAX_BYTES", MAX_BYTES_PADRAO)


def max_chars_texto() -> int:
    """Tamanho máximo do texto final normalizado, em caracteres."""
    return _limite_env("CORRECAO_MAX_CHARS", MAX_CHARS_PADRAO)


def _formatar_tamanho(n_bytes: int) -> str:
    if n_bytes >= 1024 * 1024:
        return f"{n_bytes / (1024 * 1024):.1f} MB"
    if n_bytes >= 1024:
        return f"{n_bytes / 1024:.0f} KB"
    return f"{n_bytes} bytes"


# --------------------------------------------------------------------------- #
#                              Detecção de formato                             #
# --------------------------------------------------------------------------- #


def _nome_seguro(nome_arquivo: str | None) -> str | None:
    """
    Só o nome-base, sem diretório.

    Alguns navegadores mandam o caminho inteiro ("C:\\fakepath\\resposta.pdf"),
    e o nome volta na resposta da API — não há por que ecoar caminho de cliente.
    """
    if not nome_arquivo:
        return None
    nome = re.split(r"[\\/]", nome_arquivo.strip())[-1]
    return nome[:255] or None


def _extensao(nome: str | None) -> str:
    if not nome or "." not in nome:
        return ""
    return "." + nome.rsplit(".", 1)[-1].lower()


def _eh_docx(conteudo: bytes) -> bool:
    """Zip com `word/document.xml` — distingue .docx de .odt, .xlsx, .zip comum."""
    try:
        with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo_zip:
            return "word/document.xml" in arquivo_zip.namelist()
    except zipfile.BadZipFile as exc:
        raise ErroExtracao(
            "O arquivo parece um .docx, mas está corrompido. Salve-o novamente ou envie em PDF."
        ) from exc


def _detectar_formato(
    conteudo: bytes, nome: str | None, content_type: str | None
) -> FormatoArquivo:
    """
    Decide o formato: assinatura do conteúdo > extensão > content-type.

    A assinatura vem primeiro porque extensão e content-type são declarados pelo
    cliente e erram com frequência (PDF renomeado para .txt, Swagger mandando
    `application/octet-stream` para tudo); os bytes não mentem.
    """
    extensao = _extensao(nome)
    tipo = (content_type or "").split(";", 1)[0].strip().lower()

    # 1. Assinatura
    if conteudo.startswith(_ASSINATURA_OLE):
        raise ErroExtracao(_MSG_DOC, 415)
    if conteudo[:1024].lstrip().startswith(b"%PDF-"):
        return FormatoArquivo.PDF
    if conteudo.startswith(_ASSINATURA_ZIP):
        if _eh_docx(conteudo):
            return FormatoArquivo.DOCX
        raise ErroExtracao(_MSG_FORMATO, 415)

    # 2. Extensão. Só txt pode chegar aqui legitimamente: pdf e docx teriam
    #    casado na assinatura acima.
    if extensao == ".doc":
        raise ErroExtracao(_MSG_DOC, 415)
    if extensao in _EXTENSOES:
        if _EXTENSOES[extensao] is FormatoArquivo.TXT:
            return FormatoArquivo.TXT
        raise ErroExtracao(
            f"O arquivo tem extensão {extensao}, mas o conteúdo não é um {extensao} válido. "
            "Salve-o novamente ou cole o texto no campo 'texto'."
        )
    if extensao:
        raise ErroExtracao(_MSG_FORMATO, 415)

    # 3. Sem extensão: content-type
    if tipo == "application/msword":
        raise ErroExtracao(_MSG_DOC, 415)
    if tipo in _CONTENT_TYPES:
        if _CONTENT_TYPES[tipo] is FormatoArquivo.TXT:
            return FormatoArquivo.TXT
        raise ErroExtracao("O conteúdo do arquivo não corresponde ao tipo declarado.")
    if tipo.startswith("text/"):
        return FormatoArquivo.TXT

    # 4. Nada declarado: aceita como texto se não houver byte nulo (binário),
    #    salvo UTF-16 com BOM, que tem nulos por natureza.
    if tipo in _CONTENT_TYPES_GENERICOS and (
        conteudo.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE))
        or b"\x00" not in conteudo[:8192]
    ):
        return FormatoArquivo.TXT
    raise ErroExtracao(_MSG_FORMATO, 415)


# --------------------------------------------------------------------------- #
#                               Extração por formato                           #
# --------------------------------------------------------------------------- #


def _decodificar_texto(conteudo: bytes) -> str:
    """
    Decodifica txt tentando as codificações que um aluno brasileiro produz.

    UTF-16 com BOM é o "Unicode" do Bloco de Notas antigo. `utf-8-sig` cobre
    UTF-8 com e sem BOM; cp1252 é o padrão do Windows em português; latin-1
    nunca falha e fecha a cadeia.
    """
    if conteudo.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return conteudo.decode("utf-16")
        except UnicodeDecodeError:
            pass

    texto: str | None = None
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            texto = conteudo.decode(codificacao)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        texto = conteudo.decode("latin-1")

    # Byte nulo em "texto" é binário com extensão trocada: decodificar daria lixo
    # que o corretor leria como resposta.
    if "\x00" in texto:
        raise ErroExtracao("O arquivo não parece ser texto. " + _MSG_FORMATO, 415)
    return texto


def _extrair_pdf(conteudo: bytes, limite_chars: int) -> tuple[str, list[str]]:
    """Texto página a página, com aviso de provável digitalização."""
    avisos: list[str] = []
    msg_senha = "O PDF está protegido por senha. Remova a proteção e envie de novo."
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        if leitor.is_encrypted:
            # PDF "protegido" só contra edição abre com senha vazia. Criptografia
            # AES exige o pacote `cryptography`, que não instalamos: o pypdf
            # levanta, e para o aluno o efeito é o mesmo de ter senha.
            try:
                aberto = leitor.decrypt("") != PasswordType.NOT_DECRYPTED
            except Exception as exc:
                raise ErroExtracao(msg_senha) from exc
            if not aberto:
                raise ErroExtracao(msg_senha)
        paginas = leitor.pages
        total_paginas = len(paginas)
    except ErroExtracao:
        raise
    except Exception as exc:
        logger.warning(f"Falha ao abrir PDF: {type(exc).__name__}: {exc}")
        raise ErroExtracao(
            "Não foi possível ler o PDF (arquivo corrompido ou fora do padrão). "
            "Gere o PDF novamente ou envie em .docx."
        ) from exc

    if total_paginas == 0:
        raise ErroExtracao("O PDF não tem páginas.")

    textos: list[str] = []
    nao_brancos = 0
    for numero, pagina in enumerate(paginas, start=1):
        try:
            texto_pagina = pagina.extract_text() or ""
        except Exception as exc:
            # Uma página quebrada não deve derrubar as outras: o aluno recebe a
            # correção do que foi lido e o aviso do que não foi.
            logger.warning(f"Falha ao extrair página {numero} do PDF: {type(exc).__name__}")
            avisos.append(f"Não foi possível extrair o texto da página {numero} do PDF.")
            texto_pagina = ""
        textos.append(texto_pagina)
        nao_brancos += sum(1 for c in texto_pagina if not c.isspace())
        # Parar cedo evita extrair as centenas de páginas restantes de um PDF
        # enorme. A margem de 2x existe porque a normalização pode encolher a
        # contagem (NFC junta letra + acento combinante, que alguns PDFs emitem
        # separados; invisíveis são removidos) — interromper exatamente no
        # limite recusaria resposta que, normalizada, caberia. O corte exato é
        # feito depois, sobre o texto final.
        if nao_brancos > 2 * limite_chars:
            raise ErroExtracao(f"A resposta excede o limite de {limite_chars} caracteres.", 413)

    if nao_brancos == 0:
        raise ErroExtracao(
            "Não há texto extraível no PDF — ele parece ser uma imagem digitalizada, e OCR "
            "não é suportado. Envie o arquivo original em .docx ou .txt, ou cole o texto."
        )
    if nao_brancos / total_paginas < _MIN_CHARS_POR_PAGINA:
        avisos.append(
            "PDF parece digitalizado; OCR não é suportado. Parte do texto pode não ter sido lida."
        )
    return "\n".join(textos), avisos


def _linhas_tabela(tabela: Table) -> list[str]:
    """Uma linha por linha da tabela, células separadas por ' | '."""
    linhas: list[str] = []
    for linha in tabela.rows:
        celulas: list[str] = []
        anterior = None
        for celula in linha.cells:
            # Célula mesclada aparece repetida em `row.cells`, com o mesmo
            # elemento XML por baixo; sem isso o texto sairia duplicado.
            if celula._tc is anterior:
                continue
            anterior = celula._tc
            celulas.append(" ".join(celula.text.split("\n")))
        if any(c.strip() for c in celulas):
            linhas.append(" | ".join(celulas))
    return linhas


def _extrair_docx(conteudo: bytes) -> str:
    """Parágrafos e tabelas na ordem do corpo do documento."""
    with zipfile.ZipFile(io.BytesIO(conteudo)) as arquivo_zip:
        descompactado = sum(info.file_size for info in arquivo_zip.infolist())
    if descompactado > _MAX_DOCX_DESCOMPACTADO:
        raise ErroExtracao("O .docx é grande demais depois de descompactado.", 413)

    try:
        documento = abrir_docx(io.BytesIO(conteudo))
        linhas: list[str] = []
        # Cabeçalho e rodapé ficam de fora de propósito: não são a resposta.
        for bloco in documento.iter_inner_content():
            if isinstance(bloco, Table):
                linhas.extend(_linhas_tabela(bloco))
            else:
                # `Paragraph.text` já traz quebra manual (Shift+Enter) como "\n":
                # o aluno vê duas linhas, e o corretor também deve ver.
                linhas.append(bloco.text)
    except Exception as exc:
        logger.warning(f"Falha ao ler DOCX: {type(exc).__name__}: {exc}")
        raise ErroExtracao(
            "Não foi possível ler o .docx (arquivo corrompido ou fora do padrão). "
            "Salve-o novamente ou envie em PDF."
        ) from exc
    return "\n".join(linhas)


# --------------------------------------------------------------------------- #
#                                  Normalização                                #
# --------------------------------------------------------------------------- #

_TRADUCAO_NORMALIZACAO = str.maketrans(
    {
        # Separadores que o editor mostra como quebra de linha.
        "\x0b": "\n",  # tab vertical — quebra manual em alguns exportadores
        "\x0c": "\n",  # form feed — quebra de página
        "\x85": "\n",
        "\u2028": "\n",
        "\u2029": "\n",
        # Espaços: tab vira espaço; NBSP de PDF/Word também, ou a citação do
        # corretor (com espaço comum) não casaria na conferência.
        "\t": " ",
        "\xa0": " ",
        # Invisíveis que quebram a conferência de trecho sem mudar o que se lê.
        "\u200b": None,
        "\u200c": None,
        "\u200d": None,
        "\u2060": None,
        "\ufeff": None,
        "\xad": None,  # hífen opcional
    }
)
_CONTROLE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f-\x9f]")


def _normalizar(texto: str) -> str:
    """
    Normaliza preservando linhas.

    Uma sequência de 3 ou mais linhas em branco vira uma só (resíduo de quebra
    de página e de "Enter" repetido); uma ou duas ficam como estão, para não
    afastar a numeração do que o aluno vê no próprio editor mais que o
    necessário. Linhas em branco no início e no fim são descartadas.
    """
    texto = unicodedata.normalize("NFC", texto)
    texto = texto.replace("\r\n", "\n").replace("\r", "\n")
    texto = texto.translate(_TRADUCAO_NORMALIZACAO)
    texto = _CONTROLE.sub("", texto)

    resultado: list[str] = []
    brancas = 0
    for linha in texto.split("\n"):
        linha = linha.rstrip()
        if not linha:
            brancas += 1
            continue
        if brancas and resultado:
            resultado.extend([""] * (1 if brancas >= 3 else brancas))
        brancas = 0
        resultado.append(linha)
    return "\n".join(resultado)


def _contar_paragrafos(linhas: list[str]) -> int:
    """
    Blocos de linhas não vazias separados por linha vazia.

    Sem nenhuma linha vazia, cada linha é um parágrafo: é o caso típico do docx,
    em que o parágrafo do Word vira uma linha e o espaçamento entre parágrafos é
    formatação, não linha em branco.
    """
    if "" not in linhas:
        return len(linhas)
    blocos = 0
    dentro = False
    for linha in linhas:
        if linha:
            if not dentro:
                blocos += 1
            dentro = True
        else:
            dentro = False
    return blocos


def _numerar(linhas: list[str]) -> str:
    # 3 dígitos por padrão; mais quando a numeração exigir (≥ 1000 linhas).
    largura = max(3, len(str(len(linhas))))
    return "\n".join(
        f"L{numero:0{largura}d}| {linha}" if linha else f"L{numero:0{largura}d}|"
        for numero, linha in enumerate(linhas, start=1)
    )


# --------------------------------------------------------------------------- #
#                                 Função pública                               #
# --------------------------------------------------------------------------- #


def extrair_resposta(
    conteudo: bytes | None,
    nome_arquivo: str | None,
    content_type: str | None = None,
    texto: str | None = None,
) -> RespostaExtraida:
    """
    Obtém a resposta do aluno de um arquivo OU do campo `texto`.

    Exigir exatamente uma fonte é deliberado: com as duas, qualquer escolha
    silenciosa corrige um texto que o aluno talvez não quisesse enviar.

    Campo de texto só com espaços e arquivo vazio sem nome contam como
    ausentes — é o que formulários (o Swagger incluso) mandam quando o campo
    fica em branco.

    Raises:
        ErroExtracao: com `status_code` 400, 413 ou 415 e mensagem para o usuário.
    """
    tem_texto = texto is not None and texto.strip() != ""
    tem_arquivo = conteudo is not None and (len(conteudo) > 0 or bool(nome_arquivo))

    if tem_texto and tem_arquivo:
        raise ErroExtracao("Envie a resposta como arquivo OU no campo 'texto', não os dois.")
    if not tem_texto and not tem_arquivo:
        raise ErroExtracao(
            "Nenhuma resposta enviada. Anexe um arquivo (.txt, .pdf, .docx) ou preencha "
            "o campo 'texto'."
        )

    limite_bytes = max_bytes_arquivo()
    limite_chars = max_chars_texto()
    avisos: list[str] = []
    nome: str | None = None

    if texto is not None and tem_texto:
        # Barra o texto gigante antes de normalizá-lo: normalizar 1 GB para só
        # então recusar seria pagar o custo que o limite existe para evitar.
        if len(texto) > limite_bytes:
            raise ErroExtracao(f"A resposta excede o limite de {limite_chars} caracteres.", 413)
        bruto = texto
        formato = FormatoArquivo.TEXTO
    elif conteudo is not None:
        if len(conteudo) > limite_bytes:
            raise ErroExtracao(
                f"O arquivo excede o limite de {_formatar_tamanho(limite_bytes)}.", 413
            )
        if not conteudo:
            raise ErroExtracao("O arquivo enviado está vazio.")
        nome = _nome_seguro(nome_arquivo)
        formato = _detectar_formato(conteudo, nome, content_type)
        if formato is FormatoArquivo.PDF:
            bruto, avisos = _extrair_pdf(conteudo, limite_chars)
        elif formato is FormatoArquivo.DOCX:
            bruto = _extrair_docx(conteudo)
        else:
            bruto = _decodificar_texto(conteudo)
    else:  # pragma: no cover — excluído pelas checagens de presença acima
        raise ErroExtracao("Nenhuma resposta enviada.")

    normalizado = _normalizar(bruto)
    if not normalizado.strip():
        raise ErroExtracao("A resposta está vazia.")
    if len(normalizado) > limite_chars:
        raise ErroExtracao(
            f"A resposta excede o limite de {limite_chars} caracteres (tem {len(normalizado)}).",
            413,
        )

    linhas = normalizado.split("\n")
    resposta = RespostaExtraida(
        texto=normalizado,
        texto_numerado=_numerar(linhas),
        linhas=linhas,
        formato=formato,
        nome_arquivo=nome,
        total_linhas=sum(1 for linha in linhas if linha),
        total_paragrafos=_contar_paragrafos(linhas),
        total_palavras=len(re.findall(r"\w+", normalizado)),
        avisos=avisos,
    )
    # Só metadados: o conteúdo da resposta é dado do aluno e não vai para log.
    logger.info(
        f"Resposta extraída: formato={formato.value} linhas={resposta.total_linhas} "
        f"palavras={resposta.total_palavras} avisos={len(avisos)}"
    )
    return resposta


# --------------------------------------------------------------------------- #
#                           Conferência de trechos citados                     #
# --------------------------------------------------------------------------- #

_TRADUCAO_BUSCA = str.maketrans(
    {
        # O modelo costuma "endireitar" aspas e travessões ao citar.
        "“": '"',
        "”": '"',
        "„": '"',
        "‟": '"',
        "«": '"',
        "»": '"',
        "‘": "'",
        "’": "'",
        "‚": "'",
        "‛": "'",
        "–": "-",
        "—": "-",
        "‐": "-",
        "‑": "-",
        "−": "-",
    }
)
_RETICENCIAS = re.compile(r"\.{3,}|…")
# O corretor lê o texto numerado e às vezes copia o prefixo junto do trecho.
_PREFIXO_LINHA = re.compile(r"\bL\d{3,6}\|\s?")
_MIN_TRECHO = 8
_MIN_FRAGMENTO = 12


@lru_cache(maxsize=8192)
def _normalizar_char(caractere: str) -> str:
    """Casefold + remoção de acento. Pode devolver 0, 1 ou mais caracteres."""
    decomposto = unicodedata.normalize("NFKD", caractere.translate(_TRADUCAO_BUSCA).casefold())
    return "".join(c for c in decomposto if not unicodedata.combining(c))


@lru_cache(maxsize=8)
def _indice_busca(linhas: tuple[str, ...]) -> tuple[str, tuple[int, ...]]:
    """
    Junta as linhas normalizadas num texto só, com o mapa posição → linha.

    É o que permite achar trecho que atravessa quebra de linha e ainda assim
    devolver as linhas certas. Espaços (inclusive o separador entre linhas) são
    colapsados e mapeiam para 0 — não pertencem a linha nenhuma.

    Em cache porque o corretor confere dezenas de apontamentos contra a mesma
    resposta.
    """
    texto: list[str] = []
    mapa: list[int] = []
    ultimo_espaco = True
    for numero, linha in enumerate(linhas, start=1):
        for caractere in linha:
            for c in _normalizar_char(caractere):
                if c.isspace():
                    if not ultimo_espaco:
                        texto.append(" ")
                        mapa.append(0)
                        ultimo_espaco = True
                else:
                    texto.append(c)
                    mapa.append(numero)
                    ultimo_espaco = False
        if not ultimo_espaco:
            texto.append(" ")
            mapa.append(0)
            ultimo_espaco = True
    return "".join(texto), tuple(mapa)


def _eh_borda(caractere: str) -> bool:
    return caractere.isspace() or unicodedata.category(caractere).startswith("P")


def _normalizar_trecho(trecho: str) -> str:
    partes: list[str] = []
    ultimo_espaco = True
    for caractere in trecho:
        for c in _normalizar_char(caractere):
            if c.isspace():
                if not ultimo_espaco:
                    partes.append(" ")
                    ultimo_espaco = True
            else:
                partes.append(c)
                ultimo_espaco = False
    resultado = "".join(partes)
    inicio, fim = 0, len(resultado)
    while inicio < fim and _eh_borda(resultado[inicio]):
        inicio += 1
    while fim > inicio and _eh_borda(resultado[fim - 1]):
        fim -= 1
    return resultado[inicio:fim]


def _ocorrencias(texto: str, fragmentos: list[str]) -> list[list[tuple[int, int]]]:
    """
    Ocorrências não sobrepostas da sequência de fragmentos, em ordem.

    Cada ocorrência é a lista de intervalos (início, fim) de cada fragmento. O
    passe para frente prova que a sequência existe; o passe para trás a aperta,
    ancorando cada fragmento anterior na ocorrência mais próxima do seguinte —
    sem isso, um fragmento repetido no início do texto seria atribuído a uma
    linha distante da que o corretor citou.
    """
    ocorrencias: list[list[tuple[int, int]]] = []
    inicio = 0
    while True:
        posicao = inicio
        inicios: list[int] = []
        for fragmento in fragmentos:
            achado = texto.find(fragmento, posicao)
            if achado < 0:
                return ocorrencias
            inicios.append(achado)
            posicao = achado + len(fragmento)
        # `rfind(sub, ini, fim)` exige o fragmento inteiro dentro de [ini, fim):
        # termina antes do próximo começar, logo segue não sobreposto.
        for i in range(len(fragmentos) - 2, -1, -1):
            inicios[i] = texto.rfind(fragmentos[i], inicios[i], inicios[i + 1])
        ocorrencias.append(
            [(ini, ini + len(frag)) for ini, frag in zip(inicios, fragmentos, strict=True)]
        )
        inicio = posicao


def localizar_trecho(trecho: str, linhas: list[str]) -> list[int]:
    """
    Linhas (1-based) em que o trecho citado aparece na resposta.

    Comparação tolerante ao que o modelo altera ao citar sem mudar o sentido:
    caixa, acento, espaços, aspas/travessões tipográficos, pontuação nas bordas,
    prefixo "L012| " copiado do texto numerado, e quebra de linha no meio do
    trecho. Com reticências no meio, vale se todos os fragmentos de pelo menos
    12 caracteres aparecerem em ordem.

    Devolve a união das linhas de todas as ocorrências, em ordem — com
    reticências, só as linhas dos fragmentos citados, não as do trecho omitido
    entre eles. Lista vazia
    quando não encontra — ou quando o trecho é curto demais (< 8 caracteres
    normalizados) para que encontrá-lo signifique alguma coisa.
    """
    if not trecho or not linhas:
        return []

    trecho = _PREFIXO_LINHA.sub(" ", trecho)
    pedacos = [p for p in (_normalizar_trecho(p) for p in _RETICENCIAS.split(trecho)) if p]
    if not pedacos:
        return []
    if len(pedacos) == 1:
        if len(pedacos[0]) < _MIN_TRECHO:
            return []
        fragmentos = pedacos
    else:
        fragmentos = [p for p in pedacos if len(p) >= _MIN_FRAGMENTO]
        if not fragmentos:
            return []

    texto, mapa = _indice_busca(tuple(linhas))
    encontradas: set[int] = set()
    for ocorrencia in _ocorrencias(texto, fragmentos):
        for inicio, fim in ocorrencia:
            encontradas.update(mapa[inicio:fim])
    encontradas.discard(0)
    return sorted(encontradas)
