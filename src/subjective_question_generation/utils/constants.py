"""
Constantes do sistema de geração de questões jurídicas.

Este módulo centraliza todas as constantes utilizadas
no sistema para facilitar manutenção e configuração.
"""

# Mapeamento de disciplinas jurídicas
MATERIAS = {
    "Direito Constitucional": "45f88f55c75ad199792acf683fa8b616",
    "Direito Administrativo": "7ec8a50a26280d8eca9b69bd4b961c88",
    "Direito Processual Civil": "c8e9d1f80e384587bc4a2597f1d11c79", 
    "Direito Tributário": "9b02a36d166453f20a5804420ca7e712",
    "Direito Financeiro": "bb0c37d2d5f172b98be3018d5871fde8",
    "Direito Ambiental": "0adc4eda0d9674f99b32a0b5a4fb9721",
    "Direito Civil": "0b27066cdb963e07f3138b9f88ae2a22",
    "Direito do Trabalho": "766390859617d739ec3aee652d3fca6e",
    "Direito Processual do Trabalho": "3e620ee8155b7b7c5068bafba7130402",
    "Direito Previdenciário": "6512873f8b40d256b4c83c50af7c8312",
    "Direito Urbanístico": "7f7a1c84fa9b7d04726db446fd2be55f",
    "Direito Empresarial": "b7d8e53d8bd542f7bf46f629eaa48b37",
    "Direitos Difusos e Coletivos": "2d6078c007db2f3fef1905d73a1073c8",
    "Direito Econômico": "b35cc2bf1f076a64cdf993b1ea44fa26",
    "Direito Agrário": "5678901290467gh04587y9i023456ab",
    "Direito Internacional Público e Privado": "88331e9036625331a2203315985b354a",
    "Direito Penal": "401a615656453774a59603704448031f",
    "Direito Processual Penal": "8285262e22723431a3290b22c60250a6",
    "Direito da Seguridade Social": "302e3e99a7497237981b3351a4177103",
    "Direito Eleitoral": "f697613854843446997520500a5b6262"
}

# Lista de opções de matérias disponíveis
MATERIAS_OPCOES = list(MATERIAS.keys())

# Status de execução
STATUS_EXECUCAO = {
    "PENDING": "pending",
    "RUNNING": "running", 
    "COMPLETED": "completed",
    "FAILED": "failed",
    "SKIPPED": "skipped"
}

# Mapeamento de fontes jurídicas confiáveis
FONTES_JURIDICAS = {
    "tribunais_superiores": [
        "stf.jus.br",
        "stj.jus.br", 
        "tst.jus.br",
        "stm.jus.br"
    ],
    "tribunais_regionais": [
        "trf1.jus.br",
        "trf2.jus.br",
        "trf3.jus.br",
        "trf4.jus.br",
        "trf5.jus.br"
    ],
    "legislacao": [
        "planalto.gov.br",
        "senado.leg.br",
        "camara.leg.br"
    ],
    "doutrina": [
        "jus.com.br",
        "conjur.com.br",
        "migalhas.com.br"
    ]
}


# entrada, o filtro deixa passar tudo (ver `termos_da_materia`).
TERMOS_POR_MATERIA: dict[str, tuple[str, ...]] = {
    "Direito Constitucional": (
        "constitucional",
        "constituicao",
        "direitos fundamentais",
        "adi",
        "adpf",
        "adc",
        "repercussao geral",
        "clausula petrea",
        "controle de constitucionalidade",
        "federativ",
        "mandado de injuncao",
    ),
    "Direito Administrativo": (
        "administrativ",
        "servidor publico",
        "licitac",
        "improbidade",
        "concurso publico",
        "poder de policia",
        "concessao",
        "desapropriac",
        "agente publico",
        "erario",
    ),
    "Direito Processual Civil": (
        "processual civil",
        "codigo de processo civil",
        "cpc",
        "coisa julgada",
        "litisconsorcio",
        "tutela provisoria",
        "cumprimento de sentenca",
        "agravo de instrumento",
        "competencia",
        "peticao inicial",
    ),
    "Direito Tributário": (
        "tributar",
        "imposto",
        "icms",
        "iss",
        "ipi",
        "iptu",
        "contribuicao social",
        "credito tributario",
        "lancamento",
        "isencao",
        "fisco",
    ),
    "Direito Penal": (
        "penal",
        "crime",
        "dosimetria",
        "pena",
        "tipicidade",
        "dolo",
        "homicidio",
        "furto",
        "roubo",
        "delito",
        "reu",
    ),
    "Direito Financeiro": (
        "financeir",
        "orcament",
        "responsabilidade fiscal",
        "precatorio",
        "despesa publica",
        "receita publica",
        "credito adicional",
    ),
    "Direito Ambiental": (
        "ambiental",
        "meio ambiente",
        "licenciamento ambiental",
        "dano ambiental",
        "area de preservacao",
        "poluic",
        "reserva legal",
        "unidade de conservacao",
    ),
    "Direito Civil": (
        "civil",
        "contrato",
        "responsabilidade civil",
        "posse",
        "propriedade",
        "usucapiao",
        "sucessao",
        "familia",
        "dano moral",
        "obrigac",
    ),
    "Direito do Trabalho": (
        "trabalh",
        "clt",
        "empregado",
        "empregador",
        "vinculo empregaticio",
        "salario",
        "jornada",
        "rescisao",
        "verbas rescisorias",
    ),
    "Direito Processual do Trabalho": (
        "processual do trabalho",
        "reclamacao trabalhista",
        "justica do trabalho",
        "execucao trabalhista",
        "recurso ordinario",
        "tst",
    ),
    "Direito Previdenciário": (
        "previdenciar",
        "inss",
        "aposentadoria",
        "beneficio previdenciario",
        "auxilio-doenca",
        "pensao por morte",
        "salario de contribuicao",
        "rgps",
    ),
    "Direito Urbanístico": (
        "urbanistic",
        "plano diretor",
        "parcelamento do solo",
        "zoneamento",
        "estatuto da cidade",
        "uso do solo",
        "area urbana",
    ),
    "Direito Empresarial": (
        "empresarial",
        "falencia",
        "recuperacao judicial",
        "sociedade anonima",
        "titulo de credito",
        "propriedade industrial",
        "marca",
        "socio",
    ),
    "Direitos Difusos e Coletivos": (
        "difuso",
        "coletiv",
        "acao civil publica",
        "consumidor",
        "codigo de defesa do consumidor",
        "termo de ajustamento",
        "interesse coletivo",
    ),
    "Direito Econômico": (
        "economic",
        "cade",
        "concorrencia",
        "ordem economica",
        "cartel",
        "regulac",
        "agencia reguladora",
        "abuso do poder economico",
    ),
    "Direito Agrário": (
        "agrari",
        "reforma agraria",
        "imovel rural",
        "incra",
        "posse agraria",
        "funcao social da propriedade rural",
        "terra devoluta",
    ),
    # ------------------------------------------------------------------
    # Matérias que o serviço oral não cobria. Escritas em 18/08/2026 seguindo
    # a mesma convenção: minúsculas sem acento, comparação por substring, e
    # radical truncado quando a flexão varia ("eleitor" casa "eleitoral" e
    # "eleitorais").
    #
    # Processual Penal e Eleitoral vieram primeiro por serem peça-pesadas: são
    # as que mais aparecem em prova de segunda fase com pedido de peça.
    # ------------------------------------------------------------------
    "Direito Processual Penal": (
        "processual penal",
        "codigo de processo penal",
        "cpp",
        "prisao preventiva",
        "prisao em flagrante",
        "habeas corpus",
        "inquerito policial",
        "denuncia",
        "producao antecipada de prova",
        "cadeia de custodia",
        "juiz das garantias",
        "acordo de nao persecucao",
        "nulidade processual penal",
    ),
    "Direito Eleitoral": (
        "eleitor",
        "eleicao",
        "codigo eleitoral",
        "tse",
        "inelegibilidade",
        "ficha limpa",
        "propaganda eleitoral",
        "prestacao de contas de campanha",
        "abuso de poder economico",
        "captacao ilicita de sufragio",
        "partido politico",
        "fundo partidario",
        "registro de candidatura",
        "diplomacao",
    ),
    "Direito da Seguridade Social": (
        "seguridade social",
        "custeio",
        "contribuicao previdenciaria",
        "beneficio assistencial",
        "loas",
        "salario de contribuicao",
        "carencia",
        "rgps",
        "rpps",
        "assistencia social",
        "saude suplementar",
    ),
    "Direito Internacional Público e Privado": (
        "internacional",
        "tratado",
        "convencao internacional",
        "homologacao de sentenca estrangeira",
        "carta rogatoria",
        "extradicao",
        "imunidade de jurisdicao",
        "lindb",
        "direito comparado",
        "cooperacao juridica internacional",
        "mercosul",
        "corte interamericana",
    ),
}
