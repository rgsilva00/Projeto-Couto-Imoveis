"""Modelos: constraints, imutabilidade, exclusão lógica e visibilidade.

Estes testes rodam contra o PostgreSQL — as constraints são verificadas no
banco, não só no Python. É a única forma de garantir que a regra existe
para qualquer cliente, não apenas para o ORM.
"""

from __future__ import annotations

import hashlib
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from core.choices import (
    AcaoAcesso,
    Perfil,
    StatusContrato,
    StatusSolicitacao,
    TipoImovel,
    TipoParte,
)
from core.models import (
    Contrato,
    ContratoParte,
    DocumentoGerado,
    Imovel,
    Inquilino,
    Locador,
    LogAuditoria,
    SolicitacaoAcesso,
)

Usuario = get_user_model()


class BaseDominioTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.gestor = Usuario.objects.create_user(
            username="gestor",
            email="gestor@couto.test",
            password="senha-forte-123",
            perfil=Perfil.GESTOR,
        )
        cls.operacional = Usuario.objects.create_user(
            username="operacional",
            email="operacional@couto.test",
            password="senha-forte-123",
            perfil=Perfil.OPERACIONAL,
        )
        cls.suporte = Usuario.objects.create_user(
            username="suporte",
            email="suporte@couto.test",
            password="senha-forte-123",
            perfil=Perfil.SUPORTE,
        )
        cls.maria = Inquilino.objects.create(
            nome="Maria Silva",
            cpf="111.444.777-35",
            endereco="R. das Acácias, 302",
            contato="(84) 99999-0000",
        )
        cls.joao = Locador.objects.create(
            nome="João Costa",
            cpf_cnpj="529.982.247-25",
            endereco="Av. Rio Branco, 1200",
            contato="(84) 98888-0000",
        )
        cls.inquilino_user = Usuario.objects.create_user(
            username="maria",
            email="maria@couto.test",
            password="senha-forte-123",
            first_name="Maria",
            last_name="Silva",
            perfil=Perfil.INQUILINO,
            inquilino_vinculado=cls.maria,
        )
        cls.imovel = Imovel.objects.create(
            endereco="R. das Acácias, 302, Natal/RN",
            tipo=TipoImovel.RESIDENCIAL,
            matricula="MAT-00123",
        )
        cls.contrato = Contrato.objects.create(
            numero="CTR-00001",
            imovel=cls.imovel,
            vigencia_inicio=date(2026, 1, 1),
            vigencia_fim=date(2026, 12, 31),
            valor=Decimal("1800.00"),
            status=StatusContrato.VIGENTE,
            criado_por=cls.gestor,
        )
        ContratoParte.objects.create(
            contrato=cls.contrato,
            tipo_parte=TipoParte.INQUILINO,
            inquilino=cls.maria,
        )
        ContratoParte.objects.create(
            contrato=cls.contrato,
            tipo_parte=TipoParte.LOCADOR,
            locador=cls.joao,
        )


class UsuarioTests(BaseDominioTests):
    def test_auth_user_model_aponta_para_o_usuario_customizado(self):
        self.assertEqual(settings.AUTH_USER_MODEL, "core.Usuario")
        self.assertIs(Usuario, get_user_model())

    def test_email_e_unico(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Usuario.objects.create_user(
                username="outro",
                email="gestor@couto.test",
                password="x",
                perfil=Perfil.GESTOR,
            )

    def test_perfil_aceita_apenas_os_quatro_papeis(self):
        self.assertEqual(
            {valor for valor, _ in Perfil.choices},
            {"GESTOR", "OPERACIONAL", "SUPORTE", "INQUILINO"},
        )

    def test_superusuario_pode_ser_criado_com_perfil(self):
        admin = Usuario.objects.create_superuser(
            username="admin",
            email="admin@couto.test",
            password="senha-forte-123",
            perfil=Perfil.SUPORTE,
        )
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.perfil, Perfil.SUPORTE)

    def test_iniciais_do_nome(self):
        self.assertEqual(self.inquilino_user.iniciais, "MS")


class ExclusaoLogicaTests(BaseDominioTests):
    def test_delete_arquiva_e_esconde_da_lista_padrao(self):
        maria_id = self.maria.pk
        self.maria.delete()

        self.assertFalse(Inquilino.objects.filter(pk=maria_id).exists())
        self.assertTrue(Inquilino.all_objects.filter(pk=maria_id, excluido=True).exists())

    def test_restaurar_traz_de_volta(self):
        self.maria.delete()
        self.maria.refresh_from_db()
        self.maria.restaurar()
        self.assertTrue(Inquilino.objects.filter(pk=self.maria.pk).exists())

    def test_delete_em_lote_tambem_e_logico(self):
        Inquilino.objects.filter(pk=self.maria.pk).delete()
        self.assertTrue(
            Inquilino.all_objects.filter(pk=self.maria.pk, excluido=True).exists()
        )


class ContratoConstraintTests(BaseDominioTests):
    def _novo(self, **kwargs):
        dados = {
            "numero": "CTR-90001",
            "imovel": self.imovel,
            "vigencia_inicio": date(2026, 1, 1),
            "vigencia_fim": date(2026, 12, 31),
            "valor": Decimal("1000.00"),
            "criado_por": self.gestor,
        }
        dados.update(kwargs)
        return Contrato(**dados)

    def test_vigencia_invertida_e_recusada_pelo_banco(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._novo(
                vigencia_inicio=date(2026, 12, 31), vigencia_fim=date(2026, 1, 1)
            ).save()

    def test_valor_negativo_e_recusado_pelo_banco(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._novo(valor=Decimal("-1.00")).save()

    def test_clean_entrega_mensagem_amigavel(self):
        contrato = self._novo(
            vigencia_inicio=date(2026, 12, 31), vigencia_fim=date(2026, 1, 1)
        )
        with self.assertRaises(ValidationError) as erro:
            contrato.clean()
        self.assertIn("vigencia_fim", erro.exception.message_dict)

    def test_contrato_novo_pode_ser_alterado(self):
        self.contrato.valor = Decimal("1900.00")
        self.contrato.save()
        self.contrato.refresh_from_db()
        self.assertEqual(self.contrato.valor, Decimal("1900.00"))


class ImutabilidadeTests(BaseDominioTests):
    def test_contrato_gerado_nao_pode_ser_salvo_de_novo(self):
        # A geração (Etapa 6) marca imutavel via update do serviço.
        Contrato.objects.filter(pk=self.contrato.pk).update(imutavel=True)
        self.contrato.refresh_from_db()

        self.contrato.status = StatusContrato.VENCIDO
        with self.assertRaises(ValidationError) as erro:
            self.contrato.save()
        self.assertIn("imutável", str(erro.exception))

    def test_imutavel_bloqueia_ate_o_admin(self):
        Contrato.objects.filter(pk=self.contrato.pk).update(imutavel=True)
        self.contrato.refresh_from_db()
        with self.assertRaises(ValidationError):
            self.contrato.save(update_fields=["valor"])


class ContratoParteTests(BaseDominioTests):
    def test_tipo_incoerente_e_recusado_pelo_banco(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ContratoParte.objects.create(
                contrato=self.contrato,
                tipo_parte=TipoParte.INQUILINO,
                locador=self.joao,
            )

    def test_parte_sem_pessoa_e_recusada(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ContratoParte.objects.create(
                contrato=self.contrato, tipo_parte=TipoParte.INQUILINO
            )

    def test_parte_duplicada_no_mesmo_contrato_e_recusada(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ContratoParte.objects.create(
                contrato=self.contrato,
                tipo_parte=TipoParte.INQUILINO,
                inquilino=self.maria,
            )

    def test_clean_explica_o_erro(self):
        parte = ContratoParte(
            contrato=self.contrato,
            tipo_parte=TipoParte.INQUILINO,
            locador=self.joao,
        )
        with self.assertRaises(ValidationError):
            parte.clean()

    def test_multiplos_locadores_sao_permitidos(self):
        outro = Locador.objects.create(
            nome="Rita Souza",
            cpf_cnpj="987.654.321-00",
            endereco="R. Potiguar, 45",
        )
        ContratoParte.objects.create(
            contrato=self.contrato, tipo_parte=TipoParte.LOCADOR, locador=outro
        )
        self.assertEqual(
            self.contrato.partes.filter(tipo_parte=TipoParte.LOCADOR).count(), 2
        )


class DocumentoGeradoTests(BaseDominioTests):
    def _documento(self, conteudo=b"%PDF-1.4 teste", versao=1):
        return DocumentoGerado.objects.create(
            contrato=self.contrato,
            versao=versao,
            nome_arquivo="11111111111_ACACIAS_v1_20261202.pdf",
            hash_sha256=hashlib.sha256(conteudo).hexdigest(),
            conteudo=conteudo,
            gerado_por=self.gestor,
        )

    def test_versao_unica_por_contrato(self):
        self._documento()
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._documento(versao=1)

    def test_integridade_do_conteudo(self):
        doc = self._documento()
        self.assertTrue(doc.verificar_integridade())
        self.assertEqual(doc.tamanho_bytes, len(b"%PDF-1.4 teste"))

    def test_hash_diferente_acusa_adulteracao(self):
        doc = self._documento()
        doc.conteudo = b"%PDF-1.4 adulterado"
        self.assertFalse(doc.verificar_integridade())


class SolicitacaoAcessoTests(BaseDominioTests):
    def _solicitacao(self, **kwargs):
        dados = {
            "solicitante": self.gestor,
            "alvo": self.operacional,
            "acao": AcaoAcesso.CONCEDER,
            "perfil_solicitado": Perfil.OPERACIONAL,
            "prazo_dias": 90,
            "justificativa": "Precisa operar os cadastros.",
        }
        dados.update(kwargs)
        return SolicitacaoAcesso(**dados)

    def test_operacional_exige_prazo(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._solicitacao(prazo_dias=None).save()

    def test_inquilino_nao_exige_prazo(self):
        solicitacao = self._solicitacao(
            alvo=self.inquilino_user,
            perfil_solicitado=Perfil.INQUILINO,
            prazo_dias=None,
        )
        solicitacao.save()
        self.assertEqual(solicitacao.status, StatusSolicitacao.PENDENTE)

    def test_solicitante_nao_pode_ser_executor(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._solicitacao(executor=self.gestor).save()

    def test_executor_diferente_e_aceito(self):
        solicitacao = self._solicitacao()
        solicitacao.save()
        with transaction.atomic():
            SolicitacaoAcesso.objects.filter(pk=solicitacao.pk).update(
                executor=self.suporte, status=StatusSolicitacao.CONCLUIDA
            )
        solicitacao.refresh_from_db()
        self.assertEqual(solicitacao.executor, self.suporte)


class LogAuditoriaTests(BaseDominioTests):
    def test_log_nao_pode_ser_alterado(self):
        log = LogAuditoria.objects.create(
            usuario=self.gestor,
            evento="CONTRATO_GERADO",
            entidade="Contrato",
            entidade_id=self.contrato.pk,
            detalhe={"versao": 1},
        )
        log.evento = "OUTRO"
        with self.assertRaises(ValidationError):
            log.save()

    def test_log_nao_pode_ser_apagado(self):
        log = LogAuditoria.objects.create(
            usuario=self.gestor,
            evento="ACESSO_CONCEDIDO",
            entidade="Usuario",
            entidade_id=self.operacional.pk,
        )
        with self.assertRaises(ValidationError):
            log.delete()
        self.assertTrue(LogAuditoria.objects.filter(pk=log.pk).exists())

    def test_log_aceita_usuario_nulo_para_evento_de_sistema(self):
        log = LogAuditoria.objects.create(
            usuario=None,
            evento="SISTEMA_INICIADO",
            entidade="Sistema",
            entidade_id=0,
        )
        self.assertIsNone(log.usuario)
        self.assertEqual(log.detalhe, {})


class VisibilidadeTests(BaseDominioTests):
    def test_gestor_e_operacional_veem_tudo(self):
        for usuario in (self.gestor, self.operacional):
            with self.subTest(perfil=usuario.perfil):
                self.assertIn(self.contrato, Contrato.objects.para_usuario(usuario))

    def test_suporte_nao_ve_contrato_de_negocio(self):
        self.assertFalse(
            Contrato.objects.para_usuario(self.suporte).filter(pk=self.contrato.pk).exists()
        )

    def test_inquilino_ve_apenas_os_proprios(self):
        outro = self.contrato.__class__.objects.create(
            numero="CTR-00002",
            imovel=self.imovel,
            vigencia_inicio=date(2025, 1, 1),
            vigencia_fim=date(2025, 12, 31),
            valor=Decimal("900.00"),
            criado_por=self.gestor,
        )
        vistos = Contrato.objects.para_usuario(self.inquilino_user)
        self.assertIn(self.contrato, vistos)
        self.assertNotIn(outro, vistos)

    def test_inquilino_sem_vinculo_nao_ve_nada(self):
        avulso = Usuario.objects.create_user(
            username="sem-vinculo",
            email="sem-vinculo@couto.test",
            password="x",
            perfil=Perfil.INQUILINO,
        )
        self.assertFalse(Contrato.objects.para_usuario(avulso).exists())

    def test_anonimo_nao_ve_nada(self):
        self.assertFalse(Contrato.objects.para_usuario(None).exists())
