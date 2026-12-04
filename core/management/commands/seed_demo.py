"""Popula a demonstração de produção de forma controlada.

O Render não tem shell no fluxo automatizado: quando ``SEED_DEMO=1`` e o banco
ainda não tem imóveis/contratos, o start do serviço roda o ``seed_dev`` com
``--permitir-producao``. Sem a variável (ou com dados), o comando não faz nada.
"""

from __future__ import annotations

import os

from django.core.management import call_command
from django.core.management.base import BaseCommand

from core.models import Contrato, Imovel


class Command(BaseCommand):
    help = "Popula dados fictícios de demonstração quando SEED_DEMO=1 e o banco está vazio."

    def handle(self, *args, **options):
        if os.environ.get("SEED_DEMO") != "1":
            self.stdout.write("SEED_DEMO != 1; seed de demonstração ignorado.")
            return

        if Imovel.objects.exists() or Contrato.all_objects.exists():
            self.stdout.write("O banco já tem dados; seed de demonstração ignorado.")
            return

        self.stdout.write("Banco vazio e SEED_DEMO=1: populando a demonstração…")
        call_command("seed_dev", permitir_producao=True)
