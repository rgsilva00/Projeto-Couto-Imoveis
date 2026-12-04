"""Consultas de leitura que alimentam as telas.

Os templates recebem dicionários simples; a origem é o ORM, com a
visibilidade de RN02 aplicada no queryset (``para_usuario``).
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from django.db.models import Q
from django.utils import timezone

from core.choices import StatusContrato, StatusSolicitacao
from core.models import Contrato, LogAuditoria, SolicitacaoAcesso

STATUS_LABEL = {
    StatusContrato.RASCUNHO: "Rascunho",
    StatusContrato.GERADO: "Gerado",
    StatusContrato.VIGENTE: "Vigente",
    StatusContrato.VENCIDO: "Vencido",
    StatusContrato.ENCERRADO: "Encerrado",
}


def moeda(valor: Decimal | None) -> str:
    if valor is None:
        return "—"
    inteiro, centavos = f"{valor:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


def data(valor) -> str:
    return valor.strftime("%d/%m/%Y") if valor else "—"


def data_hora(valor) -> str:
    return timezone.localtime(valor).strftime("%d/%m/%Y %H:%M") if valor else "—"


def _status(contrato: Contrato, hoje) -> tuple[str, str]:
    """Chave visual (CSS) + rótulo legível, coerentes com as datas."""
    status = contrato.status

    if status == StatusContrato.RASCUNHO:
        return "novo", STATUS_LABEL[status]
    if status == StatusContrato.GERADO:
        return "a_vencer", STATUS_LABEL[status]
    if status in {StatusContrato.VENCIDO, StatusContrato.ENCERRADO}:
        return "vencido", STATUS_LABEL[status]
    if status == StatusContrato.VIGENTE:
        if contrato.vigencia_fim < hoje:
            return "vencido", "Vencido"
        if contrato.vigencia_fim <= hoje + timedelta(days=30):
            return "a_vencer", "A vencer"
        return "vigente", "Vigente"
    return "novo", contrato.get_status_display()


def _partes(contrato: Contrato) -> tuple[list[str], list[str]]:
    locadores, inquilinos = [], []
    for parte in contrato.partes.all():
        if parte.inquilino_id:
            inquilinos.append(parte.inquilino.nome)
        elif parte.locador_id:
            locadores.append(parte.locador.nome)
    return locadores, inquilinos


def _documento(contrato: Contrato):
    documentos = list(contrato.documentos.all())
    return documentos[0] if documentos else None


def contrato_para_dict(contrato: Contrato, hoje=None) -> dict:
    hoje = hoje or timezone.localdate()
    chave, rotulo = _status(contrato, hoje)
    locadores, inquilinos = _partes(contrato)
    documento = _documento(contrato)

    return {
        "_id": contrato.pk,
        "id": contrato.pk,
        "numero": contrato.numero,
        "imovel": contrato.imovel.endereco,
        "parte": (inquilinos or locadores or ["—"])[0],
        "status": rotulo,
        "status_key": chave,
        "inicio": data(contrato.vigencia_inicio),
        "fim": data(contrato.vigencia_fim),
        "valor": moeda(contrato.valor),
        "versao": contrato.versao_atual,
        "nome_arquivo": documento.nome_arquivo if documento else "",
        "gerado_em": data_hora(documento.gerado_em) if documento else "—",
        "hash": documento.hash_sha256 if documento else "",
        "locadores": locadores,
        "inquilinos": inquilinos,
    }


def _base(usuario):
    return (
        Contrato.objects.para_usuario(usuario)
        .select_related("imovel")
        .prefetch_related("partes__inquilino", "partes__locador", "documentos")
    )


def resumo(usuario, hoje=None) -> list[dict]:
    hoje = hoje or timezone.localdate()
    base = Contrato.objects.para_usuario(usuario)

    vigentes = base.filter(
        status=StatusContrato.VIGENTE, vigencia_fim__gt=hoje + timedelta(days=30)
    ).count()
    a_vencer = base.filter(
        Q(status=StatusContrato.GERADO)
        | Q(
            status=StatusContrato.VIGENTE,
            vigencia_fim__gte=hoje,
            vigencia_fim__lte=hoje + timedelta(days=30),
        )
    ).count()
    vencidos = base.filter(
        Q(status__in=[StatusContrato.VENCIDO, StatusContrato.ENCERRADO])
        | Q(status=StatusContrato.VIGENTE, vigencia_fim__lt=hoje)
    ).count()
    novos = base.filter(
        criado_em__year=hoje.year, criado_em__month=hoje.month
    ).count()

    return [
        {"rotulo": "Vigentes", "valor": vigentes, "detalhe": "meta", "chave": "vigente"},
        {"rotulo": "A vencer", "valor": a_vencer, "detalhe": "30 dias", "chave": "a_vencer"},
        {"rotulo": "Vencidos", "valor": vencidos, "detalhe": "ação", "chave": "vencido"},
        {"rotulo": "Novos", "valor": novos, "detalhe": "este mês", "chave": "novo"},
    ]


def contratos_recentes(usuario, limite: int = 5) -> list[dict]:
    hoje = timezone.localdate()
    return [
        contrato_para_dict(contrato, hoje)
        for contrato in _base(usuario).order_by("-criado_em", "-numero")[:limite]
    ]


def buscar_contrato(usuario, numero: str | None) -> dict | None:
    if not numero:
        return None
    contrato = _base(usuario).filter(numero=numero).first()
    return contrato_para_dict(contrato) if contrato else None


def listar_contratos(
    usuario,
    *,
    termo: str = "",
    status: str = "",
    periodo: str = "",
) -> list[dict]:
    hoje = timezone.localdate()
    consulta = _base(usuario)

    if termo:
        consulta = consulta.filter(
            Q(numero__icontains=termo)
            | Q(imovel__endereco__icontains=termo)
            | Q(partes__inquilino__nome__icontains=termo)
            | Q(partes__locador__nome__icontains=termo)
        ).distinct()

    if status == "vigente":
        consulta = consulta.filter(status=StatusContrato.VIGENTE)
    elif status == "vencido":
        consulta = consulta.filter(
            Q(status__in=[StatusContrato.VENCIDO, StatusContrato.ENCERRADO])
            | Q(status=StatusContrato.VIGENTE, vigencia_fim__lt=hoje)
        )
    elif status == "a_vencer":
        consulta = consulta.filter(
            Q(status=StatusContrato.GERADO)
            | Q(
                status=StatusContrato.VIGENTE,
                vigencia_fim__gte=hoje,
                vigencia_fim__lte=hoje + timedelta(days=30),
            )
        )

    if periodo.isdigit():
        consulta = consulta.filter(vigencia_fim__year=int(periodo))

    return [contrato_para_dict(contrato, hoje) for contrato in consulta]


def contratos_do_inquilino(usuario) -> list[dict]:
    """RN02: o próprio queryset restringe ao vínculo do usuário."""
    return listar_contratos(usuario)


def historico_do_contrato(contrato: dict) -> list[dict]:
    registros = LogAuditoria.objects.filter(
        entidade="Contrato", entidade_id=contrato["_id"]
    ).select_related("usuario")
    return [
        {
            "data": data_hora(registro.criado_em),
            "usuario": _nome_usuario(registro.usuario),
            "evento": registro.evento,
            "detalhe": _texto_detalhe(registro.detalhe),
        }
        for registro in registros
    ]


def auditoria_recente(limite: int = 4) -> list[dict]:
    registros = LogAuditoria.objects.select_related("usuario")[:limite]
    return [
        {
            "data": data_hora(registro.criado_em),
            "usuario": _nome_usuario(registro.usuario),
            "evento": registro.evento,
            "entidade": f"{registro.entidade} #{registro.entidade_id}",
            "detalhe": _texto_detalhe(registro.detalhe),
        }
        for registro in registros
    ]


def solicitacoes_pendentes() -> list[dict]:
    solicitacoes = SolicitacaoAcesso.objects.filter(
        status=StatusSolicitacao.PENDENTE
    ).select_related("solicitante", "alvo")
    return [_solicitacao_para_dict(s) for s in solicitacoes]


def historico_solicitacoes(limite: int = 20) -> list[dict]:
    solicitacoes = (
        SolicitacaoAcesso.objects.exclude(status=StatusSolicitacao.PENDENTE)
        .select_related("solicitante", "alvo", "executor")[:limite]
    )
    return [_solicitacao_para_dict(s, com_status=True) for s in solicitacoes]


def solicitacoes_do_solicitante(usuario, limite: int = 20) -> list[dict]:
    solicitacoes = (
        SolicitacaoAcesso.objects.filter(solicitante=usuario)
        .select_related("alvo")
        .order_by("-criado_em")[:limite]
    )
    return [_solicitacao_para_dict(s, com_status=True) for s in solicitacoes]


def usuarios_do_sistema() -> list[dict]:
    """Contas e situação de acesso — só o Gestor vê (RN07)."""
    from core.models import Usuario

    usuarios = Usuario.objects.order_by("first_name", "username")
    return [
        {
            "id": usuario.pk,
            "nome": usuario.get_full_name() or usuario.username,
            "email": usuario.email,
            "perfil": usuario.get_perfil_display(),
            "ativo": usuario.is_active,
            "expira_em": data_hora(usuario.acesso_expira_em)
            if usuario.acesso_expira_em
            else "—",
            "vinculo": str(usuario.inquilino_vinculado or "—"),
        }
        for usuario in usuarios
    ]


def _solicitacao_para_dict(
    solicitacao: SolicitacaoAcesso, com_status: bool = False
) -> dict:
    prazo = f"{solicitacao.prazo_dias} dias" if solicitacao.prazo_dias else "—"
    dados = {
        "id": solicitacao.pk,
        "protocolo": solicitacao.protocolo,
        "criado_em": data_hora(solicitacao.criado_em),
        "solicitante": _nome_usuario(solicitacao.solicitante),
        "alvo": _nome_usuario(solicitacao.alvo),
        "alvo_email": solicitacao.alvo.email,
        "acao": solicitacao.get_acao_display(),
        "perfil": solicitacao.get_perfil_solicitado_display(),
        "prazo": prazo,
        "justificativa": solicitacao.justificativa,
        "motivo_recusa": solicitacao.motivo_recusa,
    }
    if com_status:
        dados["status"] = solicitacao.get_status_display()
        dados["status_chave"] = solicitacao.status
        dados["executor"] = (
            _nome_usuario(solicitacao.executor) if solicitacao.executor else "—"
        )
        dados["executado_em"] = data_hora(solicitacao.executado_em)
    return dados


def _nome_usuario(usuario) -> str:
    if usuario is None:
        return "Sistema"
    perfil = usuario.get_perfil_display() if hasattr(usuario, "get_perfil_display") else ""
    nome = usuario.get_full_name() or usuario.username
    return f"{nome} ({perfil})" if perfil else nome


def _texto_detalhe(detalhe: dict | None) -> str:
    if not detalhe:
        return "—"
    partes = []
    for chave, valor in detalhe.items():
        if chave in {"ip", "metodo", "rota", "user_agent"}:
            continue
        if isinstance(valor, list):
            valor = ", ".join(str(item) for item in valor)
        partes.append(f"{chave}: {valor}")
    return " · ".join(partes) or "—"
