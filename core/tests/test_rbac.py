"""RBAC no backend: a URL direta é bloqueada, não só o item de menu."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from core.auditoria import Evento
from core.models import LogAuditoria
from core.tests.base import DominioTestMixin

TELAS_PROTEGIDAS = [
    "painel",
    "cadastros",
    "contrato_novo",
    "contrato_resultado",
    "consultas",
    "area_inquilino",
    "usuarios",
    "administracao",
    "documentacao",
]

# Matriz de §6.5.4.2: 200 permitido, 403 bloqueado.
MATRIZ = {
    "gestor": {
        "painel": 200,
        "cadastros": 200,
        "contrato_novo": 200,
        "contrato_resultado": 200,
        "consultas": 200,
        "area_inquilino": 403,
        "usuarios": 200,
        "administracao": 403,
        "documentacao": 403,
    },
    "operacional": {
        "painel": 200,
        "cadastros": 200,
        "contrato_novo": 200,
        "contrato_resultado": 200,
        "consultas": 200,
        "area_inquilino": 403,
        "usuarios": 403,
        "administracao": 403,
        "documentacao": 403,
    },
    "suporte": {
        "painel": 200,
        "cadastros": 403,
        "contrato_novo": 403,
        "contrato_resultado": 403,
        "consultas": 403,
        "area_inquilino": 403,
        "usuarios": 403,
        "administracao": 200,
        "documentacao": 200,
    },
    "inquilino_user": {
        "painel": 403,
        "cadastros": 403,
        "contrato_novo": 403,
        "contrato_resultado": 403,
        "consultas": 403,
        "area_inquilino": 200,
        "usuarios": 403,
        "administracao": 403,
        "documentacao": 403,
    },
}


class RbacTests(DominioTestMixin, TestCase):
    def _url(self, nome):
        if nome == "contrato_resultado":
            return reverse(nome, args=[self.contrato.pk])
        return reverse(nome)

    def test_anonimo_e_redirecionado_ao_login_preservando_a_intencao(self):
        for nome in TELAS_PROTEGIDAS:
            with self.subTest(tela=nome):
                resposta = self.client.get(self._url(nome))
                self.assertEqual(resposta.status_code, 302)
                self.assertTrue(resposta["Location"].startswith(reverse("login")))

    def test_matriz_de_perfis(self):
        for atributo, esperados in MATRIZ.items():
            usuario = getattr(self, atributo)
            self.client.force_login(usuario)
            for nome, status in esperados.items():
                with self.subTest(perfil=usuario.perfil, tela=nome):
                    resposta = self.client.get(self._url(nome))
                    self.assertEqual(resposta.status_code, status)
            self.client.logout()

    def test_tentativa_bloqueada_vai_para_a_auditoria(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("administracao"))
        self.assertEqual(resposta.status_code, 403)
        self.assertContains(resposta, "Acesso não autorizado", status_code=403)

        registro = LogAuditoria.objects.get(evento=Evento.ACESSO_NEGADO)
        self.assertEqual(registro.usuario, self.gestor)
        self.assertEqual(registro.detalhe["perfil"], self.gestor.perfil)
        self.assertEqual(registro.detalhe["rota"], reverse("administracao"))
        self.assertIn("SUPORTE", registro.detalhe["perfis_permitidos"])

    def test_403_oferece_a_tela_inicial_do_perfil(self):
        self.client.force_login(self.inquilino_user)
        resposta = self.client.get(reverse("painel"))
        self.assertContains(resposta, reverse("area_inquilino"), status_code=403)
