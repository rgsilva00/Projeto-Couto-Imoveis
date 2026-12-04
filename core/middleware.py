"""Middleware de acesso revogado ou expirado durante a sessão (§6.5.8).

Quando o Suporte desativa a conta, o Django deixa de reconhecer o usuário,
mas a sessão continua no navegador. Aqui a sessão órfã é encerrada com uma
mensagem explícita, em vez de um genérico "faça login". O mesmo vale para o
prazo do Operacional (RN09): vencido o prazo, a sessão cai na hora.
"""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import redirect
from django.urls import reverse
from django.utils import timezone

from core.auditoria import Evento, registrar_evento
from core.services.acesso import encerrar_sessoes


class AcessoRevogadoMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if self._acesso_expirado(request):
            return self._desligar(request, expirado=True)
        if self._sessao_orfa(request):
            return self._desligar(request, expirado=False)
        return self.get_response(request)

    @staticmethod
    def _acesso_expirado(request) -> bool:
        usuario = request.user
        if not usuario.is_authenticated or not usuario.acesso_expira_em:
            return False
        return usuario.acesso_expira_em <= timezone.now()

    def _desligar(self, request, *, expirado: bool):
        usuario = request.user if request.user.is_authenticated else None
        if usuario is not None:
            usuario.is_active = False
            usuario.acesso_expira_em = None
            usuario.save(update_fields=["is_active", "acesso_expira_em"])
            encerrar_sessoes(usuario)
            registrar_evento(
                usuario=usuario,
                evento=Evento.ACESSO_EXPIRADO,
                entidade="Usuario",
                entidade_id=usuario.pk,
                detalhe={"email": usuario.email, "perfil": usuario.perfil},
            )

        request.session.flush()
        if expirado:
            messages.error(
                request, "Seu acesso expirou. Procure o Suporte Técnico."
            )
            return redirect(f"{reverse('login')}?conta=expirada")
        messages.error(
            request, "Seu acesso foi revogado. Procure o Suporte Técnico."
        )
        return redirect(f"{reverse('login')}?conta=revogada")

    @staticmethod
    def _sessao_orfa(request) -> bool:
        if request.user.is_authenticated:
            return False
        if not request.session.get("_auth_user_id"):
            return False

        caminho = request.path
        # O próprio login/logout precisa funcionar; o admin e os estáticos
        # têm tratamento próprio.
        if caminho in {reverse("login"), reverse("logout"), reverse("health")}:
            return False
        if caminho.startswith("/admin/") or caminho.startswith("/static/"):
            return False
        return True
