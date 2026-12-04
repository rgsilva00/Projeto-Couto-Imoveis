"""Garante o superusuário de produção a partir de variáveis de ambiente.

No Render não há shell interativo no fluxo automatizado; este comando roda no
pré-deploy e cria o superusuário **uma única vez** com ``ADMIN_EMAIL`` e
``ADMIN_PASSWORD``. Rodar de novo não troca a senha de quem já existe — o env
só serve para o primeiro provisionamento.
"""

from __future__ import annotations

import os

from django.core.management.base import BaseCommand

from core.choices import Perfil
from core.models import Usuario


class Command(BaseCommand):
    help = (
        "Cria o superusuário ADMIN_EMAIL/ADMIN_PASSWORD se ainda não existir "
        "(idempotente; não altera a senha de quem já existe)."
    )

    def handle(self, *args, **options):
        email = (os.environ.get("ADMIN_EMAIL") or "").strip().lower()
        senha = os.environ.get("ADMIN_PASSWORD") or ""
        username = (os.environ.get("ADMIN_USERNAME") or "admin").strip()

        if not email or not senha:
            self.stdout.write(
                self.style.WARNING(
                    "ADMIN_EMAIL/ADMIN_PASSWORD ausentes; nenhum superusuário criado."
                )
            )
            return

        existente = (
            Usuario.objects.filter(username=username).first()
            or Usuario.objects.filter(email__iexact=email).first()
        )
        if existente is not None:
            alterados = []
            if not existente.is_staff:
                existente.is_staff = True
                alterados.append("is_staff")
            if not existente.is_superuser:
                existente.is_superuser = True
                alterados.append("is_superuser")
            if not existente.is_active:
                existente.is_active = True
                alterados.append("is_active")
            if alterados:
                existente.save(update_fields=alterados)
            self.stdout.write(
                f"Superusuário {existente.username} já existe (senha preservada)."
            )
            return

        Usuario.objects.create_superuser(
            username=username,
            email=email,
            password=senha,
            perfil=Perfil.SUPORTE,
            first_name="Admin",
            last_name="Couto",
        )
        self.stdout.write(self.style.SUCCESS(f"Superusuário {username} criado."))
