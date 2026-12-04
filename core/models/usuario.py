"""Usuário do sistema — substitui o ``User`` padrão desde a primeira migração."""

from __future__ import annotations

from django.contrib.auth.models import AbstractUser
from django.db import models

from core.choices import Perfil


class Usuario(AbstractUser):
    """Identidade, perfil e permissão (§8.4.2.2).

    ``is_active`` herdado é o que a revogação de acesso desliga: o usuário
    continua existindo para auditoria, mas não autentica.
    """

    email = models.EmailField("e-mail", unique=True)
    perfil = models.CharField("perfil", max_length=20, choices=Perfil.choices)
    inquilino_vinculado = models.ForeignKey(
        "core.Inquilino",
        verbose_name="inquilino vinculado",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="usuarios",
        help_text="Preenchido apenas para o perfil Inquilino, ao conceder o acesso.",
    )
    acesso_expira_em = models.DateTimeField(
        "acesso expira em",
        null=True,
        blank=True,
        help_text="Prazo do Operacional (RN09). Vazio significa acesso sem prazo.",
    )

    REQUIRED_FIELDS = ["email", "perfil"]

    class Meta:
        verbose_name = "usuário"
        verbose_name_plural = "usuários"
        ordering = ["username"]

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    @property
    def primeiro_nome(self) -> str:
        return self.first_name or self.username

    @property
    def iniciais(self) -> str:
        nome = self.get_full_name() or self.username
        partes = [parte for parte in nome.split() if parte]
        if len(partes) >= 2:
            return f"{partes[0][0]}{partes[-1][0]}".upper()
        return nome[:1].upper()
