"""Provisionamento do superusuário de produção (pré-deploy do Render)."""

from __future__ import annotations

import os
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from core.choices import Perfil
from core.models import Usuario


class GarantirSuperusuarioTests(TestCase):
    def _rodar(self, **env):
        saida = StringIO()
        with mock.patch.dict(os.environ, env, clear=False):
            call_command("garantir_superusuario", stdout=saida)
        return saida.getvalue()

    def test_sem_variaveis_nao_cria_nada(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            saida = StringIO()
            call_command("garantir_superusuario", stdout=saida)
        self.assertIn("ausentes", saida.getvalue())
        self.assertFalse(Usuario.objects.filter(username="admin").exists())

    def test_cria_superusuario_com_o_env(self):
        self._rodar(
            ADMIN_EMAIL="admin@couto.test",
            ADMIN_PASSWORD="senha-producao-123",
            ADMIN_USERNAME="admin",
        )
        usuario = Usuario.objects.get(username="admin")
        self.assertEqual(usuario.email, "admin@couto.test")
        self.assertEqual(usuario.perfil, Perfil.SUPORTE)
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)
        self.assertTrue(usuario.is_active)
        self.assertTrue(usuario.check_password("senha-producao-123"))

    def test_nao_troca_a_senha_de_quem_ja_existe(self):
        self._rodar(
            ADMIN_EMAIL="admin@couto.test", ADMIN_PASSWORD="primeira-senha-123"
        )
        self._rodar(
            ADMIN_EMAIL="admin@couto.test", ADMIN_PASSWORD="outra-senha-456"
        )
        usuario = Usuario.objects.get(username="admin")
        self.assertTrue(usuario.check_password("primeira-senha-123"))
        self.assertFalse(usuario.check_password("outra-senha-456"))
        self.assertEqual(Usuario.objects.filter(username="admin").count(), 1)

    def test_promove_usuario_existente_sem_tocar_na_senha(self):
        usuario = Usuario.objects.create_user(
            username="admin",
            email="admin@couto.test",
            password="senha-do-usuario-123",
            perfil=Perfil.SUPORTE,
        )
        self._rodar(
            ADMIN_EMAIL="admin@couto.test", ADMIN_PASSWORD="ignorada-123"
        )
        usuario.refresh_from_db()
        self.assertTrue(usuario.is_staff)
        self.assertTrue(usuario.is_superuser)
        self.assertTrue(usuario.check_password("senha-do-usuario-123"))
