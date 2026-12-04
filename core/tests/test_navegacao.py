"""Menu e destino inicial por perfil (§6.5.4.2), agora vindos do login."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from core.navigation import (
    PERFIL_GESTOR,
    PERFIL_INQUILINO,
    PERFIL_OPERACIONAL,
    PERFIL_SUPORTE,
    primeiro_destino,
)
from core.tests.base import DominioTestMixin


class MenuPorPerfilTests(DominioTestMixin, TestCase):
    def _menu(self, usuario) -> list[str]:
        self.client.force_login(usuario)
        resposta = self.client.get(reverse("painel"))
        return [item["chave"] for item in resposta.context["menu"]]

    def test_gestor_ve_tudo_operacional(self):
        self.assertEqual(
            self._menu(self.gestor),
            ["painel", "contrato_novo", "cadastros", "consultas", "usuarios"],
        )

    def test_operacional_nao_ve_administracao(self):
        menu = self._menu(self.operacional)
        self.assertIn("contrato_novo", menu)
        self.assertNotIn("administracao", menu)
        self.assertNotIn("inquilino", menu)

    def test_suporte_ve_painel_e_administracao(self):
        menu = self._menu(self.suporte)
        self.assertIn("administracao", menu)
        self.assertNotIn("cadastros", menu)

    def test_inquilino_ve_apenas_meus_contratos(self):
        self.client.force_login(self.inquilino_user)
        resposta = self.client.get(reverse("area_inquilino"))
        menu = [item["chave"] for item in resposta.context["menu"]]
        self.assertEqual(menu, ["inquilino"])

    def test_perfil_vem_do_usuario_autenticado(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(reverse("painel"), {"perfil": "GESTOR"})
        self.assertEqual(resposta.context["perfil"], PERFIL_SUPORTE)

    def test_item_ativo_recebe_aria_current(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("cadastros"))
        self.assertContains(resposta, 'class="nav-link active"')

    def test_inquilino_nao_ve_atalhos_operacionais(self):
        self.client.force_login(self.inquilino_user)
        resposta = self.client.get(reverse("area_inquilino"))
        self.assertNotContains(resposta, reverse("contrato_novo"))
        self.assertNotContains(resposta, reverse("administracao"))

    def test_cada_perfil_tem_destino_inicial(self):
        self.assertEqual(primeiro_destino(PERFIL_GESTOR), "painel")
        self.assertEqual(primeiro_destino(PERFIL_OPERACIONAL), "painel")
        self.assertEqual(primeiro_destino(PERFIL_SUPORTE), "administracao")
        self.assertEqual(primeiro_destino(PERFIL_INQUILINO), "area_inquilino")
