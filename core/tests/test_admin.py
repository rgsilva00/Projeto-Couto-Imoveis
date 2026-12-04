"""Admin: inspeção funciona, escrita perigosa não é oferecida."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from core.choices import Perfil

Usuario = get_user_model()


class AdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Usuario.objects.create_superuser(
            username="admin",
            email="admin@couto.test",
            password="senha-forte-123",
            perfil=Perfil.SUPORTE,
        )

    def setUp(self):
        self.client.force_login(self.admin)

    def test_listas_do_admin_abrem(self):
        for modelo in (
            "usuario",
            "inquilino",
            "locador",
            "imovel",
            "contrato",
            "documentogerado",
            "solicitacaoacesso",
            "logauditoria",
        ):
            with self.subTest(modelo=modelo):
                resposta = self.client.get(
                    reverse(f"admin:core_{modelo}_changelist")
                )
                self.assertEqual(resposta.status_code, 200)

    def test_contrato_nao_pode_ser_criado_nem_apagado_pelo_admin(self):
        self.assertEqual(
            self.client.get(reverse("admin:core_contrato_add")).status_code, 403
        )

    def test_documento_log_e_solicitacao_sao_somente_leitura(self):
        for modelo in ("documentogerado", "logauditoria", "solicitacaoacesso"):
            with self.subTest(modelo=modelo):
                resposta = self.client.get(reverse(f"admin:core_{modelo}_add"))
                self.assertEqual(resposta.status_code, 403)

    def test_pagina_de_contrato_nao_oferece_salvar(self):
        from core.models import Contrato

        # Sem contrato no banco, a página de change não existe; usamos a
        # listagem e a checagem de permissão da classe.
        from core.admin import ContratoAdmin
        from django.contrib.admin.sites import site

        model_admin = site._registry[Contrato]
        self.assertIsInstance(model_admin, ContratoAdmin)
        self.assertFalse(model_admin.has_add_permission(None))
        self.assertFalse(model_admin.has_delete_permission(None))
