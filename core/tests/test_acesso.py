"""CU-02 — concessão e revogação de acesso por solicitação (RN07–RN09).

O Gestor solicita; o Suporte Técnico executa; o sistema audita. Estes testes
cobrem os fluxos A1 a A8 de §7.4.4.3 e os prazos do Operacional.
"""

from __future__ import annotations

from datetime import timedelta

from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from core.auditoria import Evento
from core.choices import AcaoAcesso, Perfil, StatusSolicitacao
from core.models import LogAuditoria, SolicitacaoAcesso, Usuario
from core.services import acesso as servico
from core.tests.base import SENHA, DominioTestMixin


class SolicitacaoTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.gestor)
        self.url = reverse("usuarios")

    def _post(self, **dados):
        base = {
            "alvo": self.suporte.pk,
            "acao": AcaoAcesso.CONCEDER,
            "perfil_solicitado": Perfil.GESTOR,
            "justificativa": "Cobre as férias do gestor.",
        }
        base.update(dados)
        return self.client.post(self.url, base)

    def test_pagina_lista_formulario_e_contas(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Solicitar acesso")
        self.assertContains(resposta, "Minhas solicitações")
        self.assertContains(resposta, "Contas do sistema")
        self.assertContains(resposta, self.suporte.email)

    def test_registra_solicitacao_pendente_com_protocolo_e_auditoria(self):
        resposta = self._post()
        self.assertRedirects(resposta, self.url, fetch_redirect_response=False)

        solicitacao = SolicitacaoAcesso.objects.exclude(
            pk=self.solicitacao.pk
        ).get()
        self.assertEqual(solicitacao.status, StatusSolicitacao.PENDENTE)
        self.assertEqual(solicitacao.solicitante, self.gestor)
        self.assertEqual(solicitacao.alvo, self.suporte)
        self.assertEqual(solicitacao.protocolo, f"SOL-{solicitacao.pk:04d}")
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.ACESSO_SOLICITADO,
                entidade_id=solicitacao.pk,
            ).exists()
        )
        # O Gestor não executa: nada mudou no usuário-alvo.
        self.suporte.refresh_from_db()
        self.assertEqual(self.suporte.perfil, Perfil.SUPORTE)

    def test_justificativa_obrigatoria(self):
        resposta = self._post(justificativa="   ")
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "justificativa é obrigatória")
        self.assertEqual(SolicitacaoAcesso.objects.count(), 1)

    def test_prazo_obrigatorio_para_operacional(self):
        resposta = self._post(
            perfil_solicitado=Perfil.OPERACIONAL, prazo_dias=""
        )
        self.assertContains(resposta, "exige prazo")
        self.assertEqual(SolicitacaoAcesso.objects.count(), 1)

    def test_conceder_perfil_que_o_alvo_ja_tem_nasce_sem_efeito(self):
        resposta = self._post(
            alvo=self.operacional.pk,
            perfil_solicitado=Perfil.OPERACIONAL,
            prazo_dias=30,
        )
        self.assertRedirects(resposta, self.url, fetch_redirect_response=False)
        solicitacao = SolicitacaoAcesso.objects.exclude(
            pk=self.solicitacao.pk
        ).get()
        self.assertEqual(solicitacao.status, StatusSolicitacao.SEM_EFEITO)

    def test_revogar_perfil_que_o_alvo_nao_tem_nasce_sem_efeito(self):
        resposta = self._post(
            alvo=self.operacional.pk,
            acao=AcaoAcesso.REVOGAR,
            perfil_solicitado=Perfil.INQUILINO,
        )
        self.assertRedirects(resposta, self.url, fetch_redirect_response=False)
        solicitacao = SolicitacaoAcesso.objects.exclude(
            pk=self.solicitacao.pk
        ).get()
        self.assertEqual(solicitacao.status, StatusSolicitacao.SEM_EFEITO)

    def test_criar_usuario_novo_na_solicitacao(self):
        resposta = self.client.post(
            self.url,
            {
                "nome": "Ana Lima",
                "email": "ana.lima@teste.couto",
                "acao": AcaoAcesso.CONCEDER,
                "perfil_solicitado": Perfil.INQUILINO,
                "inquilino": self.ana.pk,
                "justificativa": "Acesso à área do inquilino.",
            },
        )
        self.assertRedirects(resposta, self.url, fetch_redirect_response=False)

        novo = Usuario.objects.get(email="ana.lima@teste.couto")
        self.assertFalse(novo.is_active)
        self.assertFalse(novo.has_usable_password())
        self.assertEqual(novo.perfil, Perfil.INQUILINO)

        solicitacao = SolicitacaoAcesso.objects.get(alvo=novo)
        self.assertEqual(solicitacao.inquilino_vinculado, self.ana)
        self.assertEqual(solicitacao.status, StatusSolicitacao.PENDENTE)

    def test_nao_aceita_usuario_existente_e_novo_ao_mesmo_tempo(self):
        resposta = self.client.post(
            self.url,
            {
                "alvo": self.suporte.pk,
                "nome": "Outro",
                "email": "outro@teste.couto",
                "acao": AcaoAcesso.CONCEDER,
                "perfil_solicitado": Perfil.GESTOR,
                "justificativa": "Teste.",
            },
        )
        self.assertContains(resposta, "não os dois")
        self.assertEqual(SolicitacaoAcesso.objects.count(), 1)

    def test_sem_alvo_e_sem_dados_do_novo_e_erro(self):
        resposta = self.client.post(
            self.url,
            {
                "acao": AcaoAcesso.CONCEDER,
                "perfil_solicitado": Perfil.GESTOR,
                "justificativa": "Teste.",
            },
        )
        self.assertContains(resposta, "Selecione o usuário existente")
        self.assertEqual(SolicitacaoAcesso.objects.count(), 1)

    def test_gestor_nao_aparece_como_alvo_de_si_mesmo(self):
        resposta = self.client.post(
            self.url,
            {
                "alvo": self.gestor.pk,
                "acao": AcaoAcesso.CONCEDER,
                "perfil_solicitado": Perfil.GESTOR,
                "justificativa": "Teste.",
            },
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(SolicitacaoAcesso.objects.count(), 1)


class ExecucaoTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.suporte)
        self.url = reverse("solicitacao_executar")

    def test_conceder_ativa_a_conta_e_registra_a_trilha(self):
        self.inquilino_user.is_active = False
        self.inquilino_user.save(update_fields=["is_active"])

        resposta = self.client.post(self.url, {"solicitacao": self.solicitacao.pk})
        self.assertRedirects(
            resposta,
            f"{reverse('administracao')}?aba=usuarios",
            fetch_redirect_response=False,
        )

        self.inquilino_user.refresh_from_db()
        solicitacao = SolicitacaoAcesso.objects.get(pk=self.solicitacao.pk)
        self.assertTrue(self.inquilino_user.is_active)
        self.assertEqual(self.inquilino_user.perfil, Perfil.OPERACIONAL)
        self.assertIsNotNone(self.inquilino_user.acesso_expira_em)
        self.assertEqual(solicitacao.status, StatusSolicitacao.CONCLUIDA)
        self.assertEqual(solicitacao.executor, self.suporte)

        evento = LogAuditoria.objects.get(
            evento=Evento.ACESSO_CONCEDIDO, entidade_id=solicitacao.pk
        )
        self.assertEqual(evento.detalhe["solicitante"], self.gestor.email)
        self.assertEqual(evento.detalhe["executor"], self.suporte.email)
        self.assertEqual(evento.detalhe["perfil"], Perfil.OPERACIONAL)
        self.assertEqual(evento.detalhe["prazo_dias"], 90)

    def test_conceder_gera_senha_temporaria_para_conta_sem_senha(self):
        novo = Usuario.objects.create_user(
            username="novo",
            email="novo@teste.couto",
            first_name="Novo",
            last_name="Usuário",
            perfil=Perfil.GESTOR,
            is_active=False,
        )
        novo.set_unusable_password()
        novo.save(update_fields=["password"])
        solicitacao = SolicitacaoAcesso.objects.create(
            solicitante=self.gestor,
            alvo=novo,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.GESTOR,
            justificativa="Novo gestor.",
        )

        resultado = servico.executar_solicitacao(solicitacao, self.suporte)
        self.assertTrue(resultado["senha_temporaria"])
        novo.refresh_from_db()
        self.assertTrue(novo.is_active)
        self.assertTrue(novo.has_usable_password())
        self.assertTrue(
            self.client.login(
                username=novo.email, password=resultado["senha_temporaria"]
            )
        )

    def test_revogar_desativa_e_derruba_as_sessoes(self):
        outro_navegador = Client()
        outro_navegador.force_login(self.inquilino_user)
        chave = outro_navegador.session.session_key
        self.assertTrue(Session.objects.filter(session_key=chave).exists())

        self.client.force_login(self.suporte)

        solicitacao = SolicitacaoAcesso.objects.create(
            solicitante=self.gestor,
            alvo=self.inquilino_user,
            acao=AcaoAcesso.REVOGAR,
            perfil_solicitado=Perfil.INQUILINO,
            justificativa="Desligamento.",
        )
        resposta = self.client.post(self.url, {"solicitacao": solicitacao.pk})
        self.assertEqual(resposta.status_code, 302)

        self.inquilino_user.refresh_from_db()
        self.assertFalse(self.inquilino_user.is_active)
        self.assertFalse(Session.objects.filter(session_key=chave).exists())
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.ACESSO_REVOGADO, entidade_id=solicitacao.pk
            ).exists()
        )

    def test_gestor_nao_executa_e_a_tentativa_fica_registrada(self):
        self.client.force_login(self.gestor)
        resposta = self.client.post(
            self.url, {"solicitacao": self.solicitacao.pk}
        )
        self.assertEqual(resposta.status_code, 403)
        self.assertTrue(
            LogAuditoria.objects.filter(evento=Evento.ACESSO_NEGADO).exists()
        )
        self.inquilino_user.refresh_from_db()
        self.assertEqual(self.inquilino_user.perfil, Perfil.INQUILINO)

    def test_servico_recusa_executor_que_nao_e_suporte(self):
        with self.assertRaises(PermissionDenied):
            servico.executar_solicitacao(self.solicitacao, self.gestor)

    def test_servico_recusa_solicitante_como_executor(self):
        solicitacao = SolicitacaoAcesso.objects.create(
            solicitante=self.suporte,
            alvo=self.inquilino_user,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.INQUILINO,
            justificativa="Auto-atendimento indevido.",
        )
        with self.assertRaises(PermissionDenied):
            servico.executar_solicitacao(solicitacao, self.suporte)

    def test_nao_executa_duas_vezes(self):
        self.client.post(self.url, {"solicitacao": self.solicitacao.pk})
        resposta = self.client.post(
            self.url, {"solicitacao": self.solicitacao.pk}, follow=True
        )
        self.assertContains(resposta, "já está concluída")

    def test_sem_selecao_avisa_e_nao_quebra(self):
        resposta = self.client.post(self.url, {}, follow=True)
        self.assertContains(resposta, "Selecione uma solicitação")

    def test_get_nao_executa(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 405)


class RecusaTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.suporte)
        self.url = reverse("solicitacao_recusar")

    def test_recusa_exige_motivo(self):
        resposta = self.client.post(
            self.url, {"solicitacao": self.solicitacao.pk, "motivo": "  "},
            follow=True,
        )
        self.assertContains(resposta, "Informe o motivo")
        self.assertEqual(
            SolicitacaoAcesso.objects.get(pk=self.solicitacao.pk).status,
            StatusSolicitacao.PENDENTE,
        )

    def test_recusa_guarda_motivo_executor_e_auditoria(self):
        resposta = self.client.post(
            self.url,
            {
                "solicitacao": self.solicitacao.pk,
                "motivo": "Fora do escopo do cargo.",
            },
            follow=True,
        )
        self.assertContains(resposta, "recusada")

        solicitacao = SolicitacaoAcesso.objects.get(pk=self.solicitacao.pk)
        self.assertEqual(solicitacao.status, StatusSolicitacao.RECUSADA)
        self.assertEqual(solicitacao.motivo_recusa, "Fora do escopo do cargo.")
        self.assertEqual(solicitacao.executor, self.suporte)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.ACESSO_RECUSADO, entidade_id=solicitacao.pk
            ).exists()
        )

    def test_nao_recusa_o_que_ja_foi_concluido(self):
        self.client.post(
            reverse("solicitacao_executar"), {"solicitacao": self.solicitacao.pk}
        )
        resposta = self.client.post(
            self.url,
            {"solicitacao": self.solicitacao.pk, "motivo": "Tarde demais."},
            follow=True,
        )
        self.assertContains(resposta, "já está concluída")


class PrazosTests(DominioTestMixin, TestCase):
    def test_solicitacao_parada_expira(self):
        SolicitacaoAcesso.objects.filter(pk=self.solicitacao.pk).update(
            criado_em=timezone.now() - timedelta(days=servico.VALIDADE_DIAS + 1)
        )
        total = servico.expirar_solicitacoes_vencidas()
        self.assertEqual(total, 1)
        solicitacao = SolicitacaoAcesso.objects.get(pk=self.solicitacao.pk)
        self.assertEqual(solicitacao.status, StatusSolicitacao.EXPIRADA)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.SOLICITACAO_EXPIRADA, entidade_id=solicitacao.pk
            ).exists()
        )

    def test_nao_executa_solicitacao_expirada(self):
        SolicitacaoAcesso.objects.filter(pk=self.solicitacao.pk).update(
            criado_em=timezone.now() - timedelta(days=servico.VALIDADE_DIAS + 1)
        )
        self.solicitacao.refresh_from_db()
        with self.assertRaises(ValidationError):
            servico.executar_solicitacao(self.solicitacao, self.suporte)
        self.assertEqual(
            SolicitacaoAcesso.objects.get(pk=self.solicitacao.pk).status,
            StatusSolicitacao.EXPIRADA,
        )

    def test_acesso_do_operacional_expira(self):
        self.operacional.acesso_expira_em = timezone.now() - timedelta(minutes=1)
        self.operacional.save(update_fields=["acesso_expira_em"])

        total = servico.expirar_acessos_vencidos()
        self.assertEqual(total, 1)
        self.operacional.refresh_from_db()
        self.assertFalse(self.operacional.is_active)
        self.assertIsNone(self.operacional.acesso_expira_em)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.ACESSO_EXPIRADO, entidade_id=self.operacional.pk
            ).exists()
        )

    def test_login_de_acesso_expirado_avisa_e_nao_entra(self):
        self.operacional.acesso_expira_em = timezone.now() - timedelta(minutes=1)
        self.operacional.save(update_fields=["acesso_expira_em"])

        resposta = self.client.post(
            reverse("login"),
            {"email": self.operacional.email, "senha": SENHA},
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Seu acesso expirou")
        self.operacional.refresh_from_db()
        self.assertFalse(self.operacional.is_active)

    def test_sessao_aberta_cai_quando_o_prazo_vence(self):
        self.client.force_login(self.operacional)
        self.operacional.acesso_expira_em = timezone.now() - timedelta(minutes=1)
        self.operacional.save(update_fields=["acesso_expira_em"])

        resposta = self.client.get(reverse("painel"))
        self.assertEqual(resposta.status_code, 302)
        self.assertIn("conta=expirada", resposta["Location"])
        self.operacional.refresh_from_db()
        self.assertFalse(self.operacional.is_active)


class RbacAcessoTests(DominioTestMixin, TestCase):
    def test_apenas_gestor_abre_a_tela_de_usuarios(self):
        for usuario, esperado in (
            (self.gestor, 200),
            (self.operacional, 403),
            (self.suporte, 403),
            (self.inquilino_user, 403),
        ):
            with self.subTest(perfil=usuario.perfil):
                self.client.force_login(usuario)
                resposta = self.client.get(reverse("usuarios"))
                self.assertEqual(resposta.status_code, esperado)
                self.client.logout()

    def test_anonimo_vai_para_o_login(self):
        resposta = self.client.get(reverse("usuarios"))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta["Location"].startswith(reverse("login")))

    def test_suporte_nao_ve_contrato_de_negocio(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get("/consultas/")
        self.assertEqual(resposta.status_code, 403)


class InterfaceTests(DominioTestMixin, TestCase):
    def test_administracao_mostra_pendentes_e_historico(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(reverse("administracao"), {"aba": "usuarios"})
        self.assertContains(resposta, "Solicitações pendentes")
        self.assertContains(resposta, self.solicitacao.protocolo)
        self.assertContains(resposta, "Histórico de acessos")
        self.assertContains(resposta, 'name="solicitacao"')
        self.assertContains(resposta, "Executar")

    def test_pendente_sai_da_lista_depois_de_executada(self):
        self.client.force_login(self.suporte)
        self.client.post(
            reverse("solicitacao_executar"), {"solicitacao": self.solicitacao.pk}
        )
        resposta = self.client.get(reverse("administracao"), {"aba": "usuarios"})
        self.assertEqual(resposta.context["solicitacoes"], [])
        self.assertEqual(len(resposta.context["historico"]), 1)
        self.assertEqual(
            resposta.context["historico"][0]["protocolo"],
            self.solicitacao.protocolo,
        )

    def test_menu_do_gestor_tem_usuarios(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("painel"))
        self.assertContains(resposta, reverse("usuarios"))

    def test_menu_do_operacional_nao_tem_usuarios(self):
        self.client.force_login(self.operacional)
        resposta = self.client.get(reverse("painel"))
        self.assertNotContains(resposta, f'href="{reverse("usuarios")}"')
