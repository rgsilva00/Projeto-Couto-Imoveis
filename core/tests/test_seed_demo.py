"""Seed de demonstração de produção (SEED_DEMO) — comportamento controlado."""

from __future__ import annotations

import os
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from core.choices import TipoImovel
from core.models import Contrato, Imovel, Usuario


class SeedDemoTests(TestCase):
    def _rodar(self, **env):
        saida = StringIO()
        with mock.patch.dict(os.environ, env, clear=False):
            call_command("seed_demo", stdout=saida)
        return saida.getvalue()

    def test_sem_variavel_nao_popula(self):
        saida = self._rodar(SEED_DEMO="0")
        self.assertIn("ignorado", saida)
        self.assertFalse(Imovel.objects.exists())

    def test_com_dados_existentes_nao_repopula(self):
        Imovel.objects.create(
            endereco="R. Existente, 1",
            tipo=TipoImovel.RESIDENCIAL,
            matricula="MAT-EXISTENTE",
        )
        saida = self._rodar(SEED_DEMO="1")
        self.assertIn("já tem dados", saida)
        self.assertEqual(Imovel.objects.count(), 1)

    def test_banco_vazio_com_flag_popula_contas_e_contratos(self):
        saida = self._rodar(SEED_DEMO="1")
        self.assertIn("populando", saida)
        self.assertTrue(Usuario.objects.filter(username="rogerio.silva").exists())
        self.assertTrue(Usuario.objects.filter(username="maria.silva").exists())
        self.assertTrue(Contrato.all_objects.exists())
        self.assertTrue(Imovel.objects.exists())
