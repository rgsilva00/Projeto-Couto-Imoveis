"""Fixtures compartilhadas pelos testes das telas.

Cria os quatro perfis e um domínio mínimo (dois contratos, partes, um
documento e uma solicitação pendente) para que os testes de interface e de
RBAC não dependam de dados do ``seed_dev``.
"""

from __future__ import annotations

import hashlib
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone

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
SENHA = "senha-teste-123"


class DominioTestMixin:
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        hoje = timezone.localdate()

        cls.gestor = Usuario.objects.create_user(
            username="gestor",
            email="gestor@teste.couto",
            password=SENHA,
            first_name="Rogério",
            last_name="Gestor",
            perfil=Perfil.GESTOR,
        )
        cls.operacional = Usuario.objects.create_user(
            username="operacional",
            email="operacional@teste.couto",
            password=SENHA,
            first_name="Rogério",
            last_name="Operacional",
            perfil=Perfil.OPERACIONAL,
        )
        cls.suporte = Usuario.objects.create_user(
            username="suporte",
            email="suporte@teste.couto",
            password=SENHA,
            first_name="Suporte",
            last_name="Técnico",
            perfil=Perfil.SUPORTE,
        )
        cls.maria = Inquilino.objects.create(
            nome="Maria Silva",
            cpf="123.456.789-09",
            endereco="R. das Acácias, 302, Natal/RN",
            contato="(84) 99999-0000",
        )
        cls.ana = Inquilino.objects.create(
            nome="Ana Lima",
            cpf="321.654.987-91",
            endereco="Av. Rio Branco, 1200, Natal/RN",
            contato="(84) 98888-1111",
        )
        cls.joao = Locador.objects.create(
            nome="João Costa",
            cpf_cnpj="987.654.321-00",
            endereco="Av. Rio Branco, 1200, Natal/RN",
            contato="(84) 97777-2222",
        )
        cls.inquilino_user = Usuario.objects.create_user(
            username="maria",
            email="maria@teste.couto",
            password=SENHA,
            first_name="Maria",
            last_name="Silva",
            perfil=Perfil.INQUILINO,
            inquilino_vinculado=cls.maria,
        )
        cls.imovel = Imovel.objects.create(
            endereco="R. das Acácias, 302, Natal/RN",
            tipo=TipoImovel.RESIDENCIAL,
            matricula="MAT-TESTE-1",
        )
        cls.imovel_2 = Imovel.objects.create(
            endereco="Av. Rio Branco, 1200, Natal/RN",
            tipo=TipoImovel.COMERCIAL,
            matricula="MAT-TESTE-2",
        )

        cls.contrato = Contrato.objects.create(
            numero="CTR-00012",
            imovel=cls.imovel,
            vigencia_inicio=hoje - timedelta(days=30),
            vigencia_fim=hoje + timedelta(days=180),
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

        cls.contrato_vencido = Contrato.objects.create(
            numero="CTR-00010",
            imovel=cls.imovel_2,
            vigencia_inicio=hoje - timedelta(days=400),
            vigencia_fim=hoje - timedelta(days=40),
            valor=Decimal("1200.00"),
            status=StatusContrato.VENCIDO,
            criado_por=cls.gestor,
        )
        ContratoParte.objects.create(
            contrato=cls.contrato_vencido,
            tipo_parte=TipoParte.INQUILINO,
            inquilino=cls.ana,
        )

        conteudo = b"%PDF-1.4\n% teste\n%%EOF\n"
        cls.documento = DocumentoGerado.objects.create(
            contrato=cls.contrato,
            versao=1,
            nome_arquivo="CTR00012_v1.pdf",
            hash_sha256=hashlib.sha256(conteudo).hexdigest(),
            conteudo=conteudo,
            gerado_por=cls.gestor,
        )
        cls.log = LogAuditoria.objects.create(
            usuario=cls.gestor,
            evento="CONTRATO_GERADO",
            entidade="Contrato",
            entidade_id=cls.contrato.pk,
            detalhe={"versao": 1},
        )
        cls.solicitacao = SolicitacaoAcesso.objects.create(
            solicitante=cls.gestor,
            alvo=cls.inquilino_user,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.OPERACIONAL,
            prazo_dias=90,
            justificativa="Precisa operar os cadastros.",
            status=StatusSolicitacao.PENDENTE,
        )
