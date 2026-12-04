"""Popula o banco de desenvolvimento com dados fictícios (§11.2.6).

Idempotente: rodar de novo não duplica nada nem sobrescreve senhas já
definidas. Dados são inventados — nenhum CPF ou contrato real.

Além das contas e cadastros, cria o contrato de demonstração, seus
documentos e a solicitação de acesso pendente de §11.5.1.
"""

from __future__ import annotations

import hashlib
import os
from decimal import Decimal
from datetime import date, datetime, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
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
    Usuario,
)
from core.services.geracao import (
    GeracaoContratoService,
    nome_arquivo,
    renderizar_pdf,
)

SENHA_PADRAO = "couto-demo-2026"
SENHA_ADMIN = "admin-demo-2026"

# Contas de demonstração com nomes de pessoa (o login é o username; o
# produto também aceita o e-mail). O admin do Django fica como está.
CONTAS_DEMO = [
    ("rogerio.silva", "rogerio.silva@couto.demo", "Rogério", "Silva", Perfil.GESTOR),
    ("ana.souza", "ana.souza@couto.demo", "Ana", "Souza", Perfil.OPERACIONAL),
    ("carlos.mendes", "carlos.mendes@couto.demo", "Carlos", "Mendes", Perfil.SUPORTE),
]
CONTA_INQUILINO = (
    "maria.silva",
    "maria.silva@couto.demo",
    "Maria",
    "Silva",
    Perfil.INQUILINO,
)
# Contas antigas (por perfil) → contas com nome.
RENOMEAR_CONTAS = {
    "gestor": CONTAS_DEMO[0],
    "operacional": CONTAS_DEMO[1],
    "suporte": CONTAS_DEMO[2],
    "inquilino": CONTA_INQUILINO,
}

CONTRATOS_DEMO = [
    {
        "numero": "CTR-00012",
        "matricula": "MAT-2026-0001",
        "inicio": date(2026, 1, 1),
        "fim": date(2026, 12, 31),
        "valor": "1800.00",
        "status": StatusContrato.VIGENTE,
        "versao": 1,
        "inquilino": "123.456.789-09",
        "locadores": ["987.654.321-00", "654.987.321-55"],
        "gerado_em": datetime(2026, 12, 2, 14, 32),
    },
    {
        "numero": "CTR-00011",
        "matricula": "MAT-2026-0002",
        "inicio": date(2026, 3, 1),
        "fim": date(2027, 2, 28),
        "valor": "2400.00",
        "status": StatusContrato.VIGENTE,
        "versao": 2,
        "inquilino": "321.654.987-91",
        "locadores": ["111.222.333-96"],
        "gerado_em": datetime(2026, 11, 30, 9, 10),
    },
    {
        "numero": "CTR-00010",
        "matricula": "MAT-2026-0002",
        "inicio": date(2025, 12, 1),
        "fim": date(2026, 11, 30),
        "valor": "1200.00",
        "status": StatusContrato.VENCIDO,
        "versao": 1,
        "inquilino": "321.654.987-91",
        "locadores": ["654.987.321-55"],
        "gerado_em": datetime(2025, 12, 1, 10, 5),
    },
    {
        "numero": "CTR-00009",
        "matricula": "MAT-2026-0001",
        "inicio": date(2026, 1, 1),
        "fim": date(2026, 12, 31),
        "valor": "1650.00",
        "status": StatusContrato.GERADO,
        "versao": 1,
        "inquilino": "555.666.777-20",
        "locadores": ["987.654.321-00"],
        "gerado_em": datetime(2026, 1, 2, 8, 40),
    },
]


class Command(BaseCommand):
    help = "Cria contas, cadastros e contratos fictícios para desenvolvimento."

    def add_arguments(self, parser):
        parser.add_argument(
            "--senha",
            default=os.environ.get("DEMO_PASSWORD", SENHA_PADRAO),
            help="Senha das contas de demonstração (padrão: variável DEMO_PASSWORD).",
        )
        parser.add_argument(
            "--permitir-producao",
            action="store_true",
            help="Permite rodar com DEBUG=False (usado pelo seed_demo no Render).",
        )

    def _renomear_contas_antigas(self):
        """Renomeia as contas antigas por perfil para os nomes de pessoa.

        Preserva pk, contratos e vínculos (o usuário é a mesma linha); só
        troca username, e-mail e nome. Se o novo já existir, não toca.
        """
        for antigo, (novo, email, nome, sobrenome, _perfil) in RENOMEAR_CONTAS.items():
            if Usuario.objects.filter(username=novo).exists():
                continue
            usuario = Usuario.objects.filter(username=antigo).first()
            if usuario is None:
                continue
            usuario.username = novo
            usuario.email = email
            usuario.first_name = nome
            usuario.last_name = sobrenome
            usuario.save(
                update_fields=["username", "email", "first_name", "last_name"]
            )

    def _corrigir_documentos_antigos(self):
        """Troca os CPFs fictícios antigos pelos equivalentes válidos.

        A Etapa 4 passou a exigir dígito verificador. Bancos criados antes
        disso guardam valores sem dígito válido; atualizamos o próprio
        registro (preservando pk, contratos e vínculos) em vez de criar um
        cadastro duplicado.
        """
        antigos = (
            (Inquilino, "cpf", {
                "123.456.789-00": "123.456.789-09",
                "321.654.987-00": "321.654.987-91",
                "555.666.777-88": "555.666.777-20",
            }),
            (Locador, "cpf_cnpj", {
                "654.987.321-00": "654.987.321-55",
                "111.222.333-44": "111.222.333-96",
            }),
        )
        for model, campo, mapa in antigos:
            for velho, novo in mapa.items():
                existe_antigo = model.all_objects.filter(**{campo: velho}).exists()
                existe_novo = model.all_objects.filter(**{campo: novo}).exists()
                if existe_antigo and not existe_novo:
                    model.all_objects.filter(**{campo: velho}).update(
                        **{campo: novo}
                    )

    def _regenerar_documentos_antigos(self):
        """Substitui os PDFs fictícios das etapas anteriores por vias reais.

        O seed antigo gravava um ``%PDF`` mínimo, sem conteúdo. Agora a via
        sai do mesmo renderizador da geração; regeneramos o que for pequeno
        demais ou estiver com hash inválido, preservando pk e versão.
        """
        for contrato in Contrato.all_objects.prefetch_related("partes"):
            for documento in contrato.documentos.all():
                conteudo = bytes(documento.conteudo or b"")
                if documento.verificar_integridade() and len(conteudo) > 1024:
                    continue
                pdf = renderizar_pdf(contrato, documento.versao)
                DocumentoGerado.objects.filter(pk=documento.pk).update(
                    conteudo=pdf,
                    hash_sha256=hashlib.sha256(pdf).hexdigest(),
                    nome_arquivo=nome_arquivo(contrato, documento.versao),
                )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG and not options.get("permitir_producao"):
            raise CommandError(
                "seed_dev só roda com DEBUG=True; use --permitir-producao "
                "(ou o comando seed_demo) para popular uma demonstração."
            )
        senha = options["senha"]
        self._corrigir_documentos_antigos()
        self._renomear_contas_antigas()

        usuarios = CONTAS_DEMO
        criados = 0
        for username, email, nome, sobrenome, perfil in usuarios:
            usuario, criado = Usuario.objects.get_or_create(
                username=username,
                defaults={
                    "email": email,
                    "first_name": nome,
                    "last_name": sobrenome,
                    "perfil": perfil,
                },
            )
            if criado:
                usuario.set_password(senha)
                usuario.save(update_fields=["password"])
                criados += 1

        admin, criado = Usuario.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@demo.couto",
                "first_name": "Admin",
                "last_name": "Couto",
                "perfil": Perfil.SUPORTE,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if criado:
            admin.set_password(os.environ.get("DEMO_ADMIN_PASSWORD", SENHA_ADMIN))
            admin.save(update_fields=["password"])
            criados += 1

        maria, _ = Inquilino.objects.get_or_create(
            cpf="123.456.789-09",
            defaults={
                "nome": "Maria Silva",
                "endereco": "R. das Acácias, 302, Natal/RN",
                "contato": "(84) 99999-0000",
            },
        )
        ana, _ = Inquilino.objects.get_or_create(
            cpf="321.654.987-91",
            defaults={
                "nome": "Ana Lima",
                "endereco": "R. das Acácias, 101, Natal/RN",
                "contato": "(84) 98888-1111",
            },
        )
        Inquilino.objects.get_or_create(
            cpf="555.666.777-20",
            defaults={
                "nome": "Carlos Nunes",
                "endereco": "R. Potiguar, 45, Natal/RN",
                "contato": "(84) 95555-4444",
            },
        )

        username_inquilino, email_inquilino, nome_inquilino, sobrenome_inquilino, _ = CONTA_INQUILINO
        usuario_inquilino, criado = Usuario.objects.get_or_create(
            username=username_inquilino,
            defaults={
                "email": email_inquilino,
                "first_name": nome_inquilino,
                "last_name": sobrenome_inquilino,
                "perfil": Perfil.INQUILINO,
                "inquilino_vinculado": maria,
            },
        )
        if criado:
            usuario_inquilino.set_password(senha)
            usuario_inquilino.save(update_fields=["password"])
            criados += 1

        joao, _ = Locador.objects.get_or_create(
            cpf_cnpj="987.654.321-00",
            defaults={
                "nome": "João Costa",
                "endereco": "Av. Rio Branco, 1200, Natal/RN",
                "contato": "(84) 97777-2222",
            },
        )
        rita, _ = Locador.objects.get_or_create(
            cpf_cnpj="654.987.321-55",
            defaults={
                "nome": "Rita Souza",
                "endereco": "R. Potiguar, 45, Natal/RN",
                "contato": "(84) 96666-3333",
            },
        )
        ana_nunes, _ = Locador.objects.get_or_create(
            cpf_cnpj="111.222.333-96",
            defaults={
                "nome": "Ana Nunes",
                "endereco": "R. das Acácias, 101, Natal/RN",
                "contato": "(84) 94444-5555",
            },
        )

        imovel_acacias, _ = Imovel.objects.get_or_create(
            matricula="MAT-2026-0001",
            defaults={
                "endereco": "R. das Acácias, 302, Natal/RN",
                "tipo": TipoImovel.RESIDENCIAL,
            },
        )
        imovel_rio_branco, _ = Imovel.objects.get_or_create(
            matricula="MAT-2026-0002",
            defaults={
                "endereco": "Av. Rio Branco, 1200, Natal/RN",
                "tipo": TipoImovel.COMERCIAL,
            },
        )

        imoveis = {
            "MAT-2026-0001": imovel_acacias,
            "MAT-2026-0002": imovel_rio_branco,
        }
        inquilinos = {
            "123.456.789-09": maria,
            "321.654.987-91": ana,
            "555.666.777-20": Inquilino.objects.get(cpf="555.666.777-20"),
        }
        locadores = {
            "987.654.321-00": joao,
            "654.987.321-55": rita,
            "111.222.333-96": ana_nunes,
        }
        gestor = Usuario.objects.get(username=CONTAS_DEMO[0][0])

        for dados in CONTRATOS_DEMO:
            contrato, novo = Contrato.objects.get_or_create(
                numero=dados["numero"],
                defaults={
                    "imovel": imoveis[dados["matricula"]],
                    "vigencia_inicio": dados["inicio"],
                    "vigencia_fim": dados["fim"],
                    "valor": Decimal(dados["valor"]),
                    "status": dados["status"],
                    "versao_atual": dados["versao"],
                    "criado_por": gestor,
                },
            )
            if not novo:
                continue

            ContratoParte.objects.create(
                contrato=contrato,
                tipo_parte=TipoParte.INQUILINO,
                inquilino=inquilinos[dados["inquilino"]],
            )
            for cpf in dados["locadores"]:
                ContratoParte.objects.create(
                    contrato=contrato,
                    tipo_parte=TipoParte.LOCADOR,
                    locador=locadores[cpf],
                )

            documento = GeracaoContratoService().emitir_documento(
                contrato, gestor, versao=dados["versao"]
            )
            Contrato.objects.filter(pk=contrato.pk).update(imutavel=True)

            gerado_em = timezone.make_aware(
                dados["gerado_em"], timezone.get_current_timezone()
            )
            DocumentoGerado.objects.filter(pk=documento.pk).update(
                gerado_em=gerado_em
            )
            for evento, detalhe in (
                ("CONTRATO_CRIADO", {"imovel": contrato.imovel.endereco}),
                ("CONTRATO_GERADO", {"versao": dados["versao"]}),
            ):
                log = LogAuditoria.objects.create(
                    usuario=gestor,
                    evento=evento,
                    entidade="Contrato",
                    entidade_id=contrato.pk,
                    detalhe=detalhe,
                )
                # O histórico precisa parecer com o contrato, não com o seed.
                LogAuditoria.objects.filter(pk=log.pk).update(criado_em=gerado_em)

        usuario_operacional = Usuario.objects.get(username=CONTAS_DEMO[1][0])
        suporte = Usuario.objects.get(username=CONTAS_DEMO[2][0])

        SolicitacaoAcesso.objects.get_or_create(
            solicitante=gestor,
            alvo=usuario_inquilino,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.OPERACIONAL,
            defaults={
                "prazo_dias": 90,
                "justificativa": "Precisa operar os cadastros durante a temporada.",
                "status": StatusSolicitacao.PENDENTE,
            },
        )

        # Segunda pendência: revogação imediata por desligamento (A8).
        SolicitacaoAcesso.objects.get_or_create(
            solicitante=gestor,
            alvo=usuario_operacional,
            acao=AcaoAcesso.REVOGAR,
            perfil_solicitado=Perfil.OPERACIONAL,
            defaults={
                "justificativa": "Desligamento previsto para o fim da semana.",
                "status": StatusSolicitacao.PENDENTE,
            },
        )

        # Histórico: uma concessão concluída e uma recusa com motivo.
        SolicitacaoAcesso.objects.get_or_create(
            solicitante=gestor,
            alvo=usuario_inquilino,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.INQUILINO,
            defaults={
                "justificativa": "Acesso à área do inquilino para acompanhar o contrato.",
                "inquilino_vinculado": inquilinos["123.456.789-09"],
                "status": StatusSolicitacao.CONCLUIDA,
                "executor": suporte,
                "executado_em": timezone.now() - timedelta(days=20),
            },
        )
        SolicitacaoAcesso.objects.get_or_create(
            solicitante=gestor,
            alvo=usuario_operacional,
            acao=AcaoAcesso.CONCEDER,
            perfil_solicitado=Perfil.GESTOR,
            defaults={
                "justificativa": "Cobertura de férias do gestor.",
                "status": StatusSolicitacao.RECUSADA,
                "motivo_recusa": "Perfil acima da necessidade do cargo; use o Operacional.",
                "executor": suporte,
                "executado_em": timezone.now() - timedelta(days=12),
            },
        )

        self._regenerar_documentos_antigos()

        self.stdout.write(self.style.SUCCESS(f"Seed concluído ({criados} conta(s) criada(s))."))
        self.stdout.write(
            "Contas: "
            + ", ".join(u[1] for u in usuarios)
            + ", "
            + CONTA_INQUILINO[1]
            + ", admin@demo.couto"
        )
        self.stdout.write(f"Senha: {senha}")
