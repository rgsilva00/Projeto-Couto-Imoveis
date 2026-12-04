"""Autenticação real: e-mail, redirecionamento por perfil, eventos e sessão."""

from __future__ import annotations

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from core.auditoria import Evento
from core.models import LogAuditoria
from core.tests.base import SENHA, DominioTestMixin


class LoginPorEmailTests(DominioTestMixin, TestCase):
    def _login(self, email: str, senha: str = SENHA, **extra):
        dados = {"email": email, "senha": senha, **extra}
        return self.client.post(reverse("login"), dados)

    def test_email_e_senha_autenticam(self):
        resposta = self._login(self.gestor.email)
        self.assertRedirects(resposta, reverse("painel"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.gestor.pk)

    def test_redireciona_cada_perfil_para_a_primeira_tela(self):
        casos = [
            (self.gestor, "painel"),
            (self.operacional, "painel"),
            (self.suporte, "administracao"),
            (self.inquilino_user, "area_inquilino"),
        ]
        for usuario, destino in casos:
            with self.subTest(perfil=usuario.perfil):
                self.client.logout()
                resposta = self._login(usuario.email)
                self.assertRedirects(resposta, reverse(destino))

    def test_email_nao_diferencia_maiusculas(self):
        resposta = self._login(self.gestor.email.upper())
        self.assertRedirects(resposta, reverse("painel"))

    def test_backend_aceita_username_para_o_admin(self):
        from django.contrib.auth import authenticate

        self.assertEqual(authenticate(username="gestor", password=SENHA), self.gestor)

    def test_senha_errada_mostra_erro_generico_e_registra(self):
        resposta = self._login(self.gestor.email, "senha-errada")
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Usuário ou senha inválidos.")
        self.assertNotContains(resposta, "não encontrado")
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.LOGIN_FALHA, entidade_id=self.gestor.pk
            ).exists()
        )

    def test_email_inexistente_registra_sem_entidade(self):
        resposta = self._login("ninguem@teste.couto", "qualquer")
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.LOGIN_FALHA, entidade_id=0
            ).exists()
        )

    def test_conta_inativa_recebe_aviso_de_acesso_revogado(self):
        self.gestor.is_active = False
        self.gestor.save(update_fields=["is_active"])

        resposta = self._login(self.gestor.email)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Seu acesso foi revogado")
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.LOGIN_REVOGADO, entidade_id=self.gestor.pk
            ).exists()
        )

    def test_login_bem_sucedido_registra_evento_com_perfil(self):
        self._login(self.gestor.email)
        log = LogAuditoria.objects.get(evento=Evento.LOGIN_SUCESSO)
        self.assertEqual(log.usuario, self.gestor)
        self.assertEqual(log.detalhe["perfil"], self.gestor.perfil)

    def test_ja_autenticado_nao_ve_o_formulario(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(reverse("login"))
        self.assertRedirects(resposta, reverse("administracao"))

    def test_next_preserva_a_intencao(self):
        resposta = self.client.get(reverse("painel"))
        self.assertRedirects(
            resposta,
            f"{reverse('login')}?next={reverse('painel')}",
            fetch_redirect_response=False,
        )

        resposta = self._login(self.gestor.email, next=reverse("consultas"))
        self.assertRedirects(resposta, reverse("consultas"))

    def test_next_externo_e_ignorado(self):
        resposta = self._login(self.gestor.email, next="https://malicioso.example")
        self.assertRedirects(resposta, reverse("painel"))


class LoginPorUsuarioTests(DominioTestMixin, TestCase):
    """O campo da tela aceita e-mail **ou** usuário (§7.4.2, §11.5.2)."""

    def _login(self, identificador: str, senha: str = SENHA):
        return self.client.post(
            reverse("login"), {"email": identificador, "senha": senha}
        )

    def test_username_autentica_pela_tela(self):
        resposta = self._login("gestor")
        self.assertRedirects(resposta, reverse("painel"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.gestor.pk)

    def test_username_nao_diferencia_maiusculas(self):
        resposta = self._login("GESTOR")
        self.assertRedirects(resposta, reverse("painel"))

    def test_username_de_conta_revogada_mostra_o_aviso(self):
        self.suporte.is_active = False
        self.suporte.save(update_fields=["is_active"])

        resposta = self._login("suporte")
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Seu acesso foi revogado")

    def test_username_invalido_mantem_a_mensagem_generica(self):
        resposta = self._login("nao-existe")
        self.assertContains(resposta, "Usuário ou senha inválidos.")
        self.assertNotContains(resposta, "não encontrado")

    def test_tela_explica_que_aceita_os_dois(self):
        resposta = self.client.get(reverse("login"))
        self.assertContains(resposta, "E-mail ou usuário")
        self.assertContains(resposta, "Pode entrar com o e-mail ou com o usuário")
        self.assertContains(resposta, 'type="text"')


class LogoutTests(DominioTestMixin, TestCase):
    def test_logout_exige_post(self):
        self.client.force_login(self.gestor)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_logout_encerra_sessao_e_registra(self):
        self.client.force_login(self.gestor)
        resposta = self.client.post(reverse("logout"))
        self.assertRedirects(resposta, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.LOGOUT, entidade_id=self.gestor.pk
            ).exists()
        )


class HomeTests(DominioTestMixin, TestCase):
    def test_anonimo_vai_para_o_login(self):
        resposta = self.client.get(reverse("home"))
        self.assertRedirects(resposta, reverse("login"))

    def test_autenticado_vai_para_o_destino_do_perfil(self):
        for usuario, destino in (
            (self.gestor, "painel"),
            (self.suporte, "administracao"),
            (self.inquilino_user, "area_inquilino"),
        ):
            with self.subTest(perfil=usuario.perfil):
                self.client.force_login(usuario)
                resposta = self.client.get(reverse("home"))
                self.assertRedirects(resposta, reverse(destino))


class SessaoTests(TestCase):
    def test_sessao_expira_por_inatividade(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 30 * 60)
        self.assertTrue(settings.SESSION_SAVE_EVERY_REQUEST)
        self.assertTrue(settings.SESSION_EXPIRE_AT_BROWSER_CLOSE)


class AcessoRevogadoDuranteSessaoTests(DominioTestMixin, TestCase):
    def test_conta_desativada_derruba_a_sessao_com_aviso(self):
        self.client.force_login(self.gestor)
        self.gestor.is_active = False
        self.gestor.save(update_fields=["is_active"])

        resposta = self.client.get(reverse("painel"))
        self.assertRedirects(
            resposta,
            f"{reverse('login')}?conta=revogada",
            fetch_redirect_response=False,
        )
        self.assertNotIn("_auth_user_id", self.client.session)

        destino = self.client.get(reverse("login"), {"conta": "revogada"})
        self.assertContains(destino, "Seu acesso foi revogado")
