"""Backend de autenticação por e-mail (§7.4.2).

O documento define o login como **e-mail + senha**; o ``AbstractUser`` do
Django autentica por ``username``. Este backend resolve a diferença sem
abrir mão do ``ModelBackend`` (permissões, ``is_active``, ``get_user``).
"""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackend(ModelBackend):
    """Autentica por e-mail, sem diferenciar maiúsculas de minúsculas."""

    def authenticate(self, request, username=None, password=None, **kwargs):
        email = kwargs.get("email") or username
        if not email or password is None:
            return None

        Usuario = get_user_model()
        identificador = email.strip()
        try:
            usuario = Usuario.objects.get(email__iexact=identificador)
        except Usuario.DoesNotExist:
            # O admin do Django ainda autentica por ``username``; aceitar os
            # dois mantém a ferramenta de apoio utilizável sem afrouxar o
            # formulário do produto (que só aceita e-mail).
            try:
                usuario = Usuario.objects.get(username__iexact=identificador)
            except Usuario.DoesNotExist:
                # Executa o hash mesmo sem usuário: o tempo de resposta não
                # revela se o e-mail existe (§7.4.2, fluxo A1).
                Usuario().set_password(password)
                return None
        except Usuario.MultipleObjectsReturned:
            usuario = (
                Usuario.objects.filter(email__iexact=identificador)
                .order_by("pk")
                .first()
            )

        if usuario and usuario.check_password(password):
            if self.user_can_authenticate(usuario):
                return usuario
        return None
