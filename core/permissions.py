"""Autorização por perfil no backend (§6.5.4.2, RN02 e RN07).

Ocultar o item de menu não é controle de acesso: quem digitar a URL precisa
receber 403 — e a tentativa precisa ficar registrada.
"""

from __future__ import annotations

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.shortcuts import render

from core.auditoria import Evento, contexto_da_requisicao, registrar_evento
from core.navigation import primeiro_destino


def perfil_requerido(*perfis: str):
    """Exige sessão autenticada e um dos perfis informados.

    Sem sessão: redireciona ao login preservando a intenção (fluxo A3).
    Com perfil errado: 403 + evento ``ACESSO_NEGADO`` (RN07).
    """

    permitidos = frozenset(perfis)

    def decorador(view):
        @wraps(view)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())

            perfil = getattr(request.user, "perfil", None)
            if perfil not in permitidos:
                registrar_evento(
                    usuario=request.user,
                    evento=Evento.ACESSO_NEGADO,
                    entidade="Rota",
                    entidade_id=0,
                    detalhe={
                        "perfil": perfil,
                        "perfis_permitidos": sorted(permitidos),
                        **contexto_da_requisicao(request),
                    },
                )
                return render(
                    request,
                    "pages/403.html",
                    {
                        "page_title": "Acesso não autorizado",
                        "ativo": "",
                        "destino_inicial": primeiro_destino(perfil),
                    },
                    status=403,
                )

            return view(request, *args, **kwargs)

        return _wrapped

    return decorador
