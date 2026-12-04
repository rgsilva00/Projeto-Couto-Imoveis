"""Geração do contrato imutável (CU-01), assistente e download da via."""

from __future__ import annotations

import re
from datetime import date, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from core.auditoria import Evento
from core.choices import StatusContrato, TipoParte
from core.models import Contrato, DocumentoGerado, LogAuditoria
from core.services.geracao import (
    GeracaoContratoService,
    nome_arquivo,
    parse_data,
    parse_valor,
    renderizar_docx,
    renderizar_pdf,
    token_do_imovel,
)
from core.tests.base import DominioTestMixin


class LeituraDeCamposTests(SimpleTestCase):
    def test_datas_em_br_e_iso(self):
        self.assertEqual(parse_data("01/01/2027"), date(2027, 1, 1))
        self.assertEqual(parse_data("2027-12-31"), date(2027, 12, 31))
        self.assertIsNone(parse_data("31/02/2027"))
        self.assertIsNone(parse_data(""))

    def test_valores_com_mascara_e_sem_mascara(self):
        self.assertEqual(parse_valor("1.800,00"), Decimal("1800.00"))
        self.assertEqual(parse_valor("1800.00"), Decimal("1800.00"))
        self.assertEqual(parse_valor("R$ 1.800,50"), Decimal("1800.50"))
        self.assertEqual(parse_valor("1800"), Decimal("1800.00"))
        self.assertIsNone(parse_valor("abc"))
        self.assertIsNone(parse_valor("-10"))

    def test_token_do_imovel(self):
        self.assertEqual(token_do_imovel("R. das Acácias, 302, Natal/RN"), "ACACIAS")
        self.assertEqual(token_do_imovel("Av. Rio Branco, 1200, Natal/RN"), "RIO")
        self.assertEqual(token_do_imovel("Rua Potiguar, 45"), "POTIGUAR")
        self.assertEqual(token_do_imovel(""), "IMOVEL")


class GeracaoTests(DominioTestMixin, TestCase):
    def _gerar(self, **mudancas):
        dados = {
            "usuario": self.gestor,
            "imovel": self.imovel,
            "locadores": [self.joao],
            "inquilinos": [self.maria],
            "inicio": date(2027, 1, 1),
            "fim": date(2027, 12, 31),
            "valor": Decimal("1800.00"),
        }
        dados.update(mudancas)
        return GeracaoContratoService().gerar(**dados)

    def test_gera_contrato_partes_documento_e_auditoria(self):
        contrato, documento = self._gerar()

        self.assertEqual(contrato.numero, "CTR-00013")
        self.assertEqual(contrato.status, StatusContrato.GERADO)
        self.assertTrue(contrato.imutavel)
        self.assertEqual(contrato.versao_atual, 1)
        self.assertEqual(contrato.partes.count(), 2)
        self.assertTrue(
            contrato.partes.filter(
                tipo_parte=TipoParte.INQUILINO, inquilino=self.maria
            ).exists()
        )
        self.assertTrue(
            contrato.partes.filter(
                tipo_parte=TipoParte.LOCADOR, locador=self.joao
            ).exists()
        )

        self.assertEqual(documento.versao, 1)
        self.assertTrue(documento.conteudo.startswith(b"%PDF-1.4"))
        self.assertGreater(len(documento.conteudo), 2000)
        self.assertTrue(documento.verificar_integridade())
        self.assertRegex(
            documento.nome_arquivo,
            r"^12345678909_ACACIAS_v1_\d{8}\.pdf$",
        )

        evento = LogAuditoria.objects.get(
            evento=Evento.CONTRATO_GERADO, entidade_id=contrato.pk
        )
        self.assertEqual(evento.usuario, self.gestor)
        self.assertEqual(evento.detalhe["versao"], 1)
        self.assertEqual(evento.detalhe["arquivo"], documento.nome_arquivo)

    def test_sem_locador_nao_persiste_nada(self):
        antes = Contrato.all_objects.count()
        with self.assertRaises(ValidationError):
            self._gerar(locadores=[])
        self.assertEqual(Contrato.all_objects.count(), antes)
        self.assertEqual(DocumentoGerado.objects.count(), 1)  # só o da fixture

    def test_sem_inquilino_nao_persiste_nada(self):
        with self.assertRaises(ValidationError):
            self._gerar(inquilinos=[])
        self.assertEqual(Contrato.all_objects.count(), 2)

    def test_vigencia_invalida_nao_persiste_nada(self):
        with self.assertRaises(ValidationError):
            self._gerar(fim=date(2026, 12, 31))
        self.assertEqual(Contrato.all_objects.count(), 2)

    def test_contrato_gerado_recusa_update(self):
        contrato, _ = self._gerar()
        contrato.valor = Decimal("1.00")
        with self.assertRaises(ValidationError):
            contrato.save()

    def test_docx_e_pdf_saem_do_mesmo_modelo(self):
        contrato, _ = self._gerar()
        docx = renderizar_docx(contrato)
        pdf = renderizar_pdf(contrato, 1)
        self.assertTrue(docx.startswith(b"PK"))
        self.assertTrue(pdf.startswith(b"%PDF-1.4"))

    def test_nome_do_arquivo_usa_cpf_imovel_versao_e_data(self):
        contrato, _ = self._gerar()
        nome = nome_arquivo(contrato, 1, hoje=date(2026, 12, 3))
        self.assertEqual(nome, "12345678909_ACACIAS_v1_20261203.pdf")

    def test_operacional_tambem_gera(self):
        contrato, _ = self._gerar(usuario=self.operacional)
        self.assertEqual(contrato.criado_por, self.operacional)


class AssistenteTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.gestor)
        self.url = reverse("contrato_novo")

    def _selecionar_imovel(self):
        return self.client.post(
            self.url, {"acao": "selecionar_imovel", "imovel": self.imovel.pk}
        )

    def test_etapa_1_lista_os_imoveis_do_banco(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.context["etapa"], 1)
        self.assertContains(resposta, self.imovel.endereco)
        self.assertContains(resposta, self.imovel.matricula)

    def test_selecionar_imovel_avanca_para_a_etapa_2(self):
        resposta = self._selecionar_imovel()
        self.assertRedirects(
            resposta, f"{self.url}?etapa=2", fetch_redirect_response=False
        )
        estado = self.client.session["couto_contrato_novo"]
        self.assertEqual(estado["imovel"], self.imovel.pk)

    def test_nao_pula_etapa_por_url(self):
        self._selecionar_imovel()
        resposta = self.client.get(self.url, {"etapa": "4"})
        self.assertEqual(resposta.context["etapa"], 2)

    def test_avancar_sem_locador_nao_sai_da_etapa(self):
        self._selecionar_imovel()
        resposta = self.client.post(self.url, {"acao": "avancar"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.context["etapa"], 2)
        self.assertContains(resposta, "Complete esta etapa")

    def test_adicionar_e_remover_parte(self):
        self._selecionar_imovel()
        self.client.post(
            self.url, {"acao": "adicionar_locador", "pessoa": self.joao.pk}
        )
        estado = self.client.session["couto_contrato_novo"]
        self.assertEqual(estado["locadores"], [self.joao.pk])

        # Clicar de novo no mesmo cadastro não duplica.
        self.client.post(
            self.url, {"acao": "adicionar_locador", "pessoa": self.joao.pk}
        )
        self.assertEqual(
            self.client.session["couto_contrato_novo"]["locadores"], [self.joao.pk]
        )

        self.client.post(
            self.url, {"acao": f"remover_locador:{self.joao.pk}"}
        )
        self.assertEqual(
            self.client.session["couto_contrato_novo"]["locadores"], []
        )

    def test_cadastro_arquivado_nao_pode_ser_adicionado(self):
        from core.models import Inquilino

        Inquilino.all_objects.filter(pk=self.maria.pk).update(excluido=True)
        self.addCleanup(
            lambda: Inquilino.all_objects.filter(pk=self.maria.pk).update(
                excluido=False
            )
        )
        self._selecionar_imovel()
        resposta = self.client.post(
            self.url, {"acao": "adicionar_inquilino", "pessoa": self.maria.pk}
        )
        self.assertContains(resposta, "não existe ou foi arquivado")
        self.assertEqual(
            self.client.session["couto_contrato_novo"]["inquilinos"], []
        )

    def _completar_ate_a_vigencia(self):
        self._selecionar_imovel()
        self.client.post(
            self.url, {"acao": "adicionar_locador", "pessoa": self.joao.pk}
        )
        self.client.post(self.url, {"acao": "avancar"})
        self.client.post(
            self.url, {"acao": "adicionar_inquilino", "pessoa": self.maria.pk}
        )
        self.client.post(self.url, {"acao": "avancar"})

    def test_fluxo_completo_gera_e_redireciona_para_o_resultado(self):
        self._completar_ate_a_vigencia()
        resposta = self.client.post(
            self.url,
            {
                "acao": "gerar",
                "inicio": "01/01/2027",
                "fim": "31/12/2027",
                "valor": "1.800,00",
            },
        )
        contrato = Contrato.objects.get(numero="CTR-00013")
        documento = contrato.documentos.get()
        self.assertRedirects(
            resposta,
            reverse("contrato_resultado", args=[contrato.pk]),
            fetch_redirect_response=False,
        )
        self.assertNotIn("couto_contrato_novo", self.client.session)
        self.assertEqual(contrato.valor, Decimal("1800.00"))
        self.assertEqual(documento.versao, 1)
        self.assertTrue(documento.verificar_integridade())

    def test_vigencia_invalida_volta_com_erro_e_nao_grava(self):
        self._completar_ate_a_vigencia()
        resposta = self.client.post(
            self.url,
            {
                "acao": "gerar",
                "inicio": "31/12/2027",
                "fim": "01/01/2027",
                "valor": "1800",
            },
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "posterior ao início")
        self.assertFalse(Contrato.objects.filter(numero="CTR-00013").exists())

    def test_valor_invalido_volta_com_erro(self):
        self._completar_ate_a_vigencia()
        resposta = self.client.post(
            self.url,
            {
                "acao": "gerar",
                "inicio": "01/01/2027",
                "fim": "31/12/2027",
                "valor": "abc",
            },
        )
        self.assertContains(resposta, "valor mensal válido")
        self.assertFalse(Contrato.objects.filter(numero="CTR-00013").exists())

    def test_cancelar_limpa_o_rascunho(self):
        self._selecionar_imovel()
        resposta = self.client.post(self.url, {"acao": "cancelar"})
        self.assertRedirects(resposta, reverse("painel"), fetch_redirect_response=False)
        self.assertNotIn("couto_contrato_novo", self.client.session)


class DownloadTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.url = reverse("contrato_pdf", args=[self.contrato.pk])

    def test_gestor_baixa_o_pdf(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(self.url, {"baixar": "1"})
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/pdf")
        self.assertTrue(resposta["Content-Disposition"].startswith("attachment"))
        self.assertEqual(resposta.content, bytes(self.documento.conteudo))
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.DOCUMENTO_ACESSADO,
                entidade_id=self.documento.pk,
            ).exists()
        )

    def test_visualizar_entrega_inline(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(self.url)
        self.assertTrue(resposta["Content-Disposition"].startswith("inline"))
        self.assertEqual(resposta["X-Content-Type-Options"], "nosniff")

    def test_inquilino_baixa_apenas_a_propria_via(self):
        self.client.force_login(self.inquilino_user)
        propria = self.client.get(self.url)
        self.assertEqual(propria.status_code, 200)

        alheia = self.client.get(
            reverse("contrato_pdf", args=[self.contrato_vencido.pk])
        )
        self.assertEqual(alheia.status_code, 404)

    def test_suporte_nao_acessa_documento_de_negocio(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 403)

    def test_hash_divergente_nao_entrega_o_arquivo(self):
        self.client.force_login(self.gestor)
        DocumentoGerado.objects.filter(pk=self.documento.pk).update(
            hash_sha256="0" * 64
        )
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 409)
        self.assertIn("integridade", resposta.content.decode().lower())
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.DOCUMENTO_INTEGRIDADE_FALHA
            ).exists()
        )

    def test_contrato_sem_documento_da_404(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(
            reverse("contrato_pdf", args=[self.contrato_vencido.pk])
        )
        self.assertEqual(resposta.status_code, 404)


class NovaVersaoTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.gestor)
        self.url = reverse("contrato_nova_versao", args=[self.contrato.pk])

    def test_nova_versao_preserva_a_anterior(self):
        resposta = self.client.post(self.url)
        self.assertRedirects(
            resposta,
            reverse("contrato_resultado", args=[self.contrato.pk]),
            fetch_redirect_response=False,
        )

        contrato = Contrato.all_objects.get(pk=self.contrato.pk)
        self.assertEqual(contrato.versao_atual, 2)
        versoes = list(contrato.documentos.values_list("versao", flat=True))
        self.assertEqual(versoes, [2, 1])
        nova = contrato.documentos.get(versao=2)
        self.assertTrue(nova.verificar_integridade())
        self.assertGreater(len(nova.conteudo), 2000)
        self.assertTrue(
            LogAuditoria.objects.filter(
                evento=Evento.CONTRATO_NOVA_VERSAO,
                entidade_id=contrato.pk,
            ).exists()
        )

    def test_get_nao_gera_versao(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 405)

    def test_suporte_nao_gera_versao(self):
        self.client.force_login(self.suporte)
        resposta = self.client.post(self.url)
        self.assertEqual(resposta.status_code, 403)


class ResultadoTests(DominioTestMixin, TestCase):
    def test_resultado_inexistente_da_404(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("contrato_resultado", args=[99999]))
        self.assertEqual(resposta.status_code, 404)

    def test_consultas_aponta_para_o_pdf_real(self):
        self.client.force_login(self.gestor)
        resposta = self.client.get(reverse("consultas"), {"contrato": "CTR-00012"})
        self.assertContains(
            resposta, reverse("contrato_pdf", args=[self.contrato.pk])
        )
        self.assertContains(resposta, "Gerar nova versão")
