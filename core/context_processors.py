"""Dados de sessão disponíveis em todos os templates.

Substitui o ``?perfil=`` provisório da Etapa 1: o menu e a identificação do
usuário passam a vir do usuário autenticado, não da querystring.
"""

from __future__ import annotations

from django.conf import settings

from core.choices import Perfil, StatusSolicitacao
from core.models import SolicitacaoAcesso
from core.navigation import PERFIL_LABEL, menu_para


def contexto_app(request) -> dict:
    usuario = getattr(request, "user", None)

    if usuario is None or not usuario.is_authenticated:
        return {
            "perfil": "",
            "perfil_label": "",
            "menu": [],
            "usuario_nome": "",
            "usuario_email": "",
            "usuario_iniciais": "",
            "notificacoes": 0,
            "versao_assets": settings.ASSET_VERSION,
        }

    perfil = getattr(usuario, "perfil", "")
    notificacoes = 0
    if perfil == Perfil.SUPORTE:
        notificacoes = SolicitacaoAcesso.objects.filter(
            status=StatusSolicitacao.PENDENTE
        ).count()

    nome = usuario.get_full_name() or usuario.username
    iniciais = getattr(usuario, "iniciais", "")
    if not iniciais:
        partes = [parte for parte in nome.split() if parte]
        iniciais = (
            f"{partes[0][0]}{partes[-1][0]}".upper()
            if len(partes) >= 2
            else nome[:1].upper()
        )

    return {
        "perfil": perfil,
        "perfil_label": PERFIL_LABEL.get(perfil, perfil),
        "menu": menu_para(perfil),
        "usuario_nome": nome,
        "usuario_email": usuario.email,
        "usuario_iniciais": iniciais,
        "notificacoes": notificacoes,
        "versao_assets": settings.ASSET_VERSION,
    }
