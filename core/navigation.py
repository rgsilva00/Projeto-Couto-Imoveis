"""Menu lateral por perfil (wireframe §6.5.4.2).

A regra de visibilidade nasce aqui, mas a autorização real é feita no
backend (ver Etapa 3). Ocultar item de menu não é controle de acesso.
"""

PERFIL_GESTOR = "GESTOR"
PERFIL_OPERACIONAL = "OPERACIONAL"
PERFIL_SUPORTE = "SUPORTE"
PERFIL_INQUILINO = "INQUILINO"

PERFIS = (PERFIL_GESTOR, PERFIL_OPERACIONAL, PERFIL_SUPORTE, PERFIL_INQUILINO)

PERFIL_LABEL = {
    PERFIL_GESTOR: "Gestor",
    PERFIL_OPERACIONAL: "Operacional",
    PERFIL_SUPORTE: "Suporte Técnico",
    PERFIL_INQUILINO: "Inquilino",
}

# item: chave, rótulo, nome da URL, ícone Bootstrap Icons, perfis autorizados
MENU = [
    {
        "chave": "painel",
        "rotulo": "Painel",
        "url": "painel",
        "icone": "bi-speedometer2",
        "perfis": {PERFIL_GESTOR, PERFIL_OPERACIONAL, PERFIL_SUPORTE},
    },
    {
        "chave": "contrato_novo",
        "rotulo": "Novo Contrato",
        "url": "contrato_novo",
        "icone": "bi-file-earmark-plus",
        "perfis": {PERFIL_GESTOR, PERFIL_OPERACIONAL},
    },
    {
        "chave": "cadastros",
        "rotulo": "Cadastros",
        "url": "cadastros",
        "icone": "bi-people",
        "perfis": {PERFIL_GESTOR, PERFIL_OPERACIONAL},
    },
    {
        "chave": "consultas",
        "rotulo": "Consultas",
        "url": "consultas",
        "icone": "bi-search",
        "perfis": {PERFIL_GESTOR, PERFIL_OPERACIONAL},
    },
    {
        "chave": "usuarios",
        "rotulo": "Usuários",
        "url": "usuarios",
        "icone": "bi-person-gear",
        "perfis": {PERFIL_GESTOR},
    },
    {
        "chave": "inquilino",
        "rotulo": "Meus Contratos",
        "url": "area_inquilino",
        "icone": "bi-file-earmark-text",
        "perfis": {PERFIL_INQUILINO},
    },
    {
        "chave": "administracao",
        "rotulo": "Administração",
        "url": "administracao",
        "icone": "bi-shield-lock",
        "perfis": {PERFIL_SUPORTE},
    },
]


def menu_para(perfil: str) -> list[dict]:
    """Itens de menu visíveis para o perfil informado."""
    return [item for item in MENU if perfil in item["perfis"]]


def primeiro_destino(perfil: str) -> str:
    """Tela inicial de cada perfil (§6.5.2). Perfil desconhecido cai no painel."""
    return {
        PERFIL_GESTOR: "painel",
        PERFIL_OPERACIONAL: "painel",
        PERFIL_SUPORTE: "administracao",
        PERFIL_INQUILINO: "area_inquilino",
    }.get(perfil, "painel")
