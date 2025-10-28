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