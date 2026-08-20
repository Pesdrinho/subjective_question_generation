from subjective_question_generation.models.evidence import EvidenceItem
from subjective_question_generation.models.rag_references import ReferenciasRAGCollection
from subjective_question_generation.models.schemas import QuesitoPergunta
from subjective_question_generation.utils.document_scope_validator import (
    LABEL_LASTRO_AUSENTE,
    validar_escopo_documental,
)


def _refs(conteudo: str) -> ReferenciasRAGCollection:
    refs = ReferenciasRAGCollection()
    refs.adicionar_resultados(
        "consulta",
        [
            {
                "content": conteudo,
                "similarity": 0.9,
                "metadata": {
                    "document_name": "documento_ancora.md",
                    "source": "documento_ancora.md",
                    "tipo": "jurisprudencia",
                    "area": "Direito Civil",
                },
            }
        ],
    )
    return refs


def test_detecta_quesito_financeiro_com_adi_ec_e_adct_sem_lastro():
    refs = _refs(
        "Lei Complementar Federal autoriza o uso de percentual dos depósitos "
        "judiciais e administrativos para pagamento de precatórios, mantendo "
        "fundo de reserva para devolução ao depositante."
    )
    # `QuesitoPergunta` neste repositório é PLANO — sem `quesito_variavel` nem
    # `criterios` aninhados, que são a forma do serviço oral. O validador
    # aceita as duas; o teste usa a daqui.
    quesitos = [
        QuesitoPergunta(
            nome="Defesa da constitucionalidade do uso de depósitos.",
            conceito_0="Não responde ao caso.",
            conceito_1="Responde de forma superficial.",
            conceito_2="Menciona a lei complementar e o fundo de reserva.",
            conceito_3="Cita EC 99/2017, art. 102 do ADCT e ADIs 5353, 5354, 5356.",
            conceito_4="Explora a evolução constitucional completa dos precatórios.",
        )
    ]

    resultado = validar_escopo_documental(
        texto_apoio="Estado usa depósitos para pagar precatórios.",
        perguntas=[
            "Explique o mecanismo de uso dos depósitos.",
            "Analise a constitucionalidade da medida.",
        ],
        padrao_resposta="A resposta trata da lei complementar e do fundo de reserva.",
        quesitos_especificos=quesitos,
        referencias_rag=refs,
    )

    assert not resultado.is_valid
    labels = {issue.label for issue in resultado.issues}
    assert "emenda constitucional/ADCT" in labels
    assert "controle concentrado/ações constitucionais" in labels


def test_detecta_texto_e_pergunta_civil_com_terceirizacao_sem_lastro():
    refs = _refs(
        "O dano moral reflexo por ricochete pode se caracterizar ainda que a "
        "vítima direta sobreviva. Familiares próximos podem sofrer dano moral "
        "autônomo diante de lesão grave do ente querido."
    )

    resultado = validar_escopo_documental(
        texto_apoio=(
            "A criança sofreu lesão grave. A prefeitura contratou empresa "
            "terceirizada e houve falha na fiscalização da instalação."
        ),
        perguntas=[
            "Analise o dano moral reflexo dos pais.",
            "Quais argumentos a Procuradoria poderia apresentar sobre a empresa terceirizada?",
        ],
        padrao_resposta="Os pais podem sofrer dano reflexo autônomo.",
        quesitos_especificos=[],
        referencias_rag=refs,
    )

    assert not resultado.is_valid
    assert resultado.has_blocking_issues
    assert any(issue.label == "terceirização/fiscalização contratual" for issue in resultado.issues)


def test_nao_sinaliza_termo_quando_presente_no_documento():
    refs = _refs(
        "A Administração Pública deve fiscalizar a empresa terceirizada e pode "
        "discutir fiscalização contratual e responsabilidade subsidiária em "
        "caso de terceirização."
    )

    resultado = validar_escopo_documental(
        texto_apoio="A prefeitura fiscalizou contrato com empresa terceirizada.",
        perguntas=["Analise a terceirização no caso."],
        padrao_resposta="A fiscalização contratual aparece no documento-base.",
        quesitos_especificos=[],
        referencias_rag=refs,
    )

    assert resultado.is_valid


class TestLastroAusente:
    """
    Sem material recuperado, o validador precisa DIZER que não validou.

    O retorno antecipado anterior devolvia `is_valid=True` com zero issues —
    indistinguível de "varreu tudo e está limpo". É o pior desfecho para um
    gate: ele some do relatório exatamente na execução em que a fonte caiu.
    """

    def _sem_lastro(self, **kwargs):
        base = dict(
            texto_apoio="A prefeitura contratou empresa terceirizada.",
            perguntas=["Analise a responsabilidade civil do Estado no caso."],
            padrao_resposta="Aplica-se o art. 37, §6º, da Constituição Federal.",
            quesitos_especificos=[],
            referencias_rag=None,
        )
        base.update(kwargs)
        return validar_escopo_documental(**base)

    def test_registra_issue_em_vez_de_aprovar_em_silencio(self):
        resultado = self._sem_lastro()

        assert not resultado.is_valid
        assert [i.label for i in resultado.issues] == [LABEL_LASTRO_AUSENTE]

    def test_a_issue_e_warning_e_nao_bloqueante(self):
        """
        Fonte indisponível é fato de disponibilidade, não defeito da questão.

        Bloquear aqui reprovaria toda geração feita com as fontes fora do ar —
        e reprovação errada é o que ensina a equipe a desligar o gate.
        """
        resultado = self._sem_lastro()

        assert resultado.issues[0].severity == "warning"
        assert not resultado.has_blocking_issues

    def test_vale_tambem_para_colecao_rag_vazia(self):
        """Coleção presente porém vazia é o mesmo caso de `None`."""
        resultado = self._sem_lastro(referencias_rag=ReferenciasRAGCollection())

        assert [i.label for i in resultado.issues] == [LABEL_LASTRO_AUSENTE]

    def test_pergunta_em_padrao_nao_vira_bloqueante_por_falta_de_lastro(self):
        """
        A regressão que a severidade protege.

        Em `padrao` a pergunta é a seção bloqueante, e o texto usado aqui cita
        `art. 37` e a Constituição — termos controlados. Se a ausência de
        lastro fosse tratada como extrapolação comum, esta geração seria
        reprovada por a fonte estar fora do ar.
        """
        resultado = self._sem_lastro(tipo_questao="padrao")

        assert not resultado.has_blocking_issues

    def test_nao_dispara_quando_ha_lastro(self):
        """A issue é sobre ausência de material, não sobre qualidade dele."""
        resultado = validar_escopo_documental(
            texto_apoio="A prefeitura fiscalizou contrato com empresa terceirizada.",
            perguntas=["Analise a terceirização no caso."],
            padrao_resposta="A fiscalização contratual aparece no documento-base.",
            quesitos_especificos=[],
            referencias_rag=_refs(
                "A Administração deve fiscalizar a empresa terceirizada e responde "
                "por falha na fiscalização contratual em caso de terceirização."
            ),
        )

        assert LABEL_LASTRO_AUSENTE not in {i.label for i in resultado.issues}

    def test_legislacao_sozinha_ja_conta_como_lastro(self):
        """
        O lastro é a união de TODAS as fontes (doc 04 §1, correção 3).

        Se só a legislação conferida responder, houve material contra o que
        validar — e afirmar `lastro_ausente` ali seria mentira.
        """
        resultado = self._sem_lastro(
            legislacao=[
                {
                    "texto": (
                        "Art. 37, §6º As pessoas jurídicas de direito público "
                        "responderão pelos danos que seus agentes causarem a "
                        "terceiros, na qualidade de responsabilidade civil do estado."
                    )
                }
            ]
        )

        assert LABEL_LASTRO_AUSENTE not in {i.label for i in resultado.issues}


def test_tribunal_do_julgado_compõe_o_lastro_de_escopo():
    refs = _refs("A liberdade religiosa protege decisões existenciais do paciente capaz.")
    julgado = EvidenceItem(
        evidence_id="JURISAI:STF:Rcl 81227",
        source_type="judgment",
        authority_level="secondary",
        verification_status="retrieved",
        title="RECLAMAÇÃO Rcl 81227",
        full_text="A decisão aplica tese de repercussão geral sobre liberdade religiosa.",
        tribunal="STF",
        process_number="Rcl 81227",
    )

    resultado = validar_escopo_documental(
        texto_apoio="Paciente capaz recusou tratamento por motivo religioso.",
        perguntas=["Examine a autonomia da paciente."],
        padrao_resposta="O STF protege a decisão livre, informada e esclarecida.",
        quesitos_especificos=[],
        referencias_rag=refs,
        jurisprudencia=[julgado],
    )

    assert resultado.is_valid


class TestPonderacaoNaoDisparaEmLinguagemCorrente:
    """
    Regressão de um falso positivo medido, não hipotético.

    Em 20/08/2026 o lote final produziu a **primeira** issue bloqueante de
    escopo desde que o gate foi ligado. Era falso positivo: a pergunta pedia
    "de que forma a gravidade da culpa e a extensão do dano (art. 944 do
    Código Civil) devem ser sopesadas para garantir a **proporcionalidade** da
    verba indenizatória" — a fórmula corrente de arbitramento de dano moral,
    não a teoria constitucional da ponderação. A âncora tratava exatamente do
    mesmo assunto e apenas não escrevia a palavra.

    É a mesma espécie do caso "procuradoria", que gerou duas reprovações
    bloqueantes numa questão sem defeito algum. Falso positivo custa mais caro
    que falso negativo: é ele que ensina a equipe a desligar o gate.
    """

    PERGUNTA_REAL = (
        "Na hipótese de arbitramento pelo critério equitativo, de que forma a "
        "gravidade da culpa do agente e a extensão do dano (art. 944 do Código "
        "Civil) devem ser sopesadas para garantir a proporcionalidade da verba "
        "indenizatória?"
    )

    def _validar(self, pergunta: str):
        return validar_escopo_documental(
            texto_apoio="Mariana perdeu seu animal de estimação por negligência de terceiro.",
            perguntas=[pergunta],
            padrao_resposta="O arbitramento observa a extensão do dano.",
            quesitos_especificos=[],
            # O art. 944 e o Código Civil entram no lastro de propósito: na
            # execução real eles estavam na âncora, e sem isso o rótulo
            # "dispositivo normativo externo" dispararia e o teste passaria a
            # medir outra coisa.
            referencias_rag=_refs(
                "A perda de animal de estimação pode gerar dano extrapatrimonial. "
                "O arbitramento equitativo observa a extensão do dano causado, "
                "nos termos do art. 944 do Código Civil."
            ),
            tipo_questao="padrao",
        )

    def test_proporcionalidade_de_verba_indenizatoria_nao_bloqueia(self):
        resultado = self._validar(self.PERGUNTA_REAL)

        rotulos = {i.label for i in resultado.issues}
        assert "teoria da ponderação" not in rotulos
        assert not resultado.has_blocking_issues

    def test_razoabilidade_sozinha_tambem_nao_bloqueia(self):
        resultado = self._validar(
            "O valor deve observar a razoabilidade diante da extensão do dano."
        )

        assert "teoria da ponderação" not in {i.label for i in resultado.issues}

    def test_invocacao_doutrinaria_explicita_continua_disparando(self):
        """
        A régua não foi desligada, só estreitada: a invocação doutrinária
        continua sendo extrapolação quando a fonte não a sustenta.
        """
        resultado = self._validar(
            "Aplique o princípio da proporcionalidade em sentido estrito ao caso."
        )

        assert "teoria da ponderação" in {i.label for i in resultado.issues}

    def test_teoria_da_ponderacao_nominal_continua_disparando(self):
        resultado = self._validar("Analise o caso pela teoria da ponderação.")

        assert "teoria da ponderação" in {i.label for i in resultado.issues}
