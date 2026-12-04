"""Decisões visuais de §6.5 conferidas no HTML e no CSS.

São testes de contrato: se alguém voltar a apontar para um CDN, trocar a
paleta ou quebrar o foco visível, a suíte avisa.
"""

from __future__ import annotations

from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.tests.base import DominioTestMixin

RAIZ = Path(settings.BASE_DIR)
CSS = RAIZ / "static" / "css" / "couto.css"


class SemDependenciaExternaTests(DominioTestMixin, TestCase):
    TELAS = ["painel", "cadastros", "contrato_novo", "consultas"]

    def setUp(self):
        self.client.force_login(self.gestor)

    def test_nenhuma_tela_carrega_recurso_de_cdn(self):
        for nome in self.TELAS:
            with self.subTest(tela=nome):
                html = self.client.get(reverse(nome)).content.decode()
                for host in (
                    "cdn.jsdelivr.net",
                    "cdnjs.cloudflare.com",
                    "unpkg.com",
                    "fonts.googleapis.com",
                    "code.jquery.com",
                ):
                    self.assertNotIn(host, html)

    def test_assets_sao_servidos_localmente(self):
        html = self.client.get(reverse("painel")).content.decode()
        self.assertIn("/static/vendor/adminlte/css/adminlte.min.css", html)
        self.assertIn("/static/vendor/bootstrap/js/bootstrap.bundle.min.js", html)
        self.assertIn("/static/css/couto.css", html)


class AcessibilidadeTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.gestor)

    def test_idioma_e_skip_link(self):
        html = self.client.get(reverse("painel")).content.decode()
        self.assertIn('<html lang="pt-BR"', html)
        self.assertIn('class="skip-link"', html)
        self.assertIn('href="#conteudo"', html)
        self.assertIn('id="conteudo"', html)

    def test_documento_tem_um_unico_h1(self):
        for nome in ["painel", "consultas"]:
            with self.subTest(tela=nome):
                html = self.client.get(reverse(nome)).content.decode()
                self.assertEqual(html.count("<h1"), 1)

        self.client.force_login(self.suporte)
        html = self.client.get(reverse("administracao")).content.decode()
        self.assertEqual(html.count("<h1"), 1)

    def test_status_nunca_depende_so_da_cor(self):
        """Status é texto + ponto; a cor é reforço (§6.5.11)."""
        resposta = self.client.get(reverse("painel"))
        self.assertContains(resposta, 'class="status status--vigente"')
        self.assertContains(resposta, "Vigente")

    def test_formulario_de_login_tem_botao_de_mostrar_senha(self):
        self.client.logout()
        html = self.client.get(reverse("login")).content.decode()
        self.assertIn("data-toggle-password", html)
        self.assertIn('aria-pressed="false"', html)


class TokensDaPaletaTests(SimpleTestCase):
    def setUp(self):
        self.css = CSS.read_text(encoding="utf-8")

    def test_arquivo_existe(self):
        self.assertTrue(CSS.exists())

    def test_cores_do_documento_estao_declaradas(self):
        for cor in (
            "#ffffff",
            "#e0e0ea",
            "#162230",
            "#3c3939",
            "#58587f",
            "#deebf7",
            "#d4a03c",
            "#1f6b54",
            "#a33a3a",
        ):
            with self.subTest(cor=cor):
                self.assertIn(cor, self.css.lower())

    def test_medidas_do_wireframe(self):
        self.assertIn("--couto-sidebar: 240px", self.css)
        self.assertIn("--couto-margem: 32px", self.css)
        self.assertIn("--couto-raio: 4px", self.css)

    def test_foco_visivel_de_2px(self):
        self.assertIn("outline: 2px solid var(--couto-foco)", self.css)

    def test_respeita_prefers_reduced_motion(self):
        self.assertIn("prefers-reduced-motion: reduce", self.css)

    def test_alvos_de_toque_de_44px(self):
        self.assertIn("min-height: 44px", self.css)
