"""Concessão e revogação de acesso por solicitação (CU-02).

O Gestor registra a solicitação; o Suporte Técnico executa (RN07). Toda
transição deixa trilha: quem pediu, quem executou, perfil e prazo (RN08).
O Operacional recebe prazo obrigatório e revogável a qualquer momento (RN09).
"""

from __future__ import annotations

import re
import secrets
import unicodedata
from datetime import timedelta

from django.contrib.sessions.models import Session
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from core.auditoria import Evento, registrar_evento
from core.choices import AcaoAcesso, Perfil, StatusSolicitacao
from core.models import Inquilino, SolicitacaoAcesso, Usuario

# A6: solicitação parada além deste prazo perde validade e exige nova.
VALIDADE_DIAS = 7

PRAZO_MAXIMO_DIAS = 3650

# Sem 0/O/1/l/I: a senha temporária é lida em voz alta e digitada à mão.
ALFABETO_SENHA = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _senha_temporaria() -> str:
    return "Couto-" + "".join(secrets.choice(ALFABETO_SENHA) for _ in range(10))


# ---------------------------------------------------------------------------
# Solicitação (Gestor)
# ---------------------------------------------------------------------------


@transaction.atomic
def criar_solicitacao(
    *,
    solicitante: Usuario,
    acao: str,
    perfil_solicitado: str,
    justificativa: str,
    alvo: Usuario | None = None,
    novo_usuario: dict | None = None,
    prazo_dias: int | None = None,
    inquilino: Inquilino | None = None,
) -> tuple[SolicitacaoAcesso, str | None]:
    """Registra o pedido do Gestor. Devolve ``(solicitação, aviso)``.

    ``aviso`` explica quando o pedido nasce **sem efeito** (A4/A5): o
    registro fica para a trilha, mas não há o que executar.
    """
    if solicitante.perfil != Perfil.GESTOR:
        raise PermissionDenied("Somente o Gestor registra solicitações (RN07).")

    if acao not in AcaoAcesso.values:
        raise ValidationError("Escolha conceder ou revogar.")
    if perfil_solicitado not in Perfil.values:
        raise ValidationError("Escolha um perfil válido.")
    if not (justificativa or "").strip():
        raise ValidationError("A justificativa é obrigatória (A3).")

    if acao == AcaoAcesso.CONCEDER and perfil_solicitado == Perfil.OPERACIONAL:
        if not prazo_dias:
            raise ValidationError(
                "Conceder o perfil Operacional exige prazo em dias (RN09)."
            )
        if not 1 <= int(prazo_dias) <= PRAZO_MAXIMO_DIAS:
            raise ValidationError(
                f"O prazo deve ficar entre 1 e {PRAZO_MAXIMO_DIAS} dias."
            )
    else:
        prazo_dias = None

    if novo_usuario:
        alvo = _criar_usuario_pendente(novo_usuario, perfil_solicitado)
    if alvo is None:
        raise ValidationError("Selecione o usuário que receberá ou perderá o acesso.")
    if alvo.pk == solicitante.pk:
        raise ValidationError("Você já opera o sistema com este perfil.")

    if acao == AcaoAcesso.CONCEDER and perfil_solicitado == Perfil.INQUILINO:
        inquilino = inquilino or alvo.inquilino_vinculado
        if inquilino is None:
            raise ValidationError(
                "Vincule o usuário a um inquilino cadastrado para conceder "
                "o perfil Inquilino (RN02)."
            )
    else:
        inquilino = None

    aviso = _sem_efeito(acao, perfil_solicitado, alvo)

    solicitacao = SolicitacaoAcesso.objects.create(
        solicitante=solicitante,
        alvo=alvo,
        acao=acao,
        perfil_solicitado=perfil_solicitado,
        prazo_dias=prazo_dias,
        justificativa=justificativa.strip(),
        inquilino_vinculado=inquilino,
        status=StatusSolicitacao.SEM_EFEITO if aviso else StatusSolicitacao.PENDENTE,
        executado_em=timezone.now() if aviso else None,
    )

    registrar_evento(
        usuario=solicitante,
        evento=Evento.ACESSO_SOLICITADO,
        entidade="SolicitacaoAcesso",
        entidade_id=solicitacao.pk,
        detalhe={
            "protocolo": solicitacao.protocolo,
            "alvo": alvo.email,
            "acao": acao,
            "perfil": perfil_solicitado,
            "prazo_dias": prazo_dias,
            "justificativa": solicitacao.justificativa,
            "sem_efeito": bool(aviso),
        },
    )
    return solicitacao, aviso


def _sem_efeito(acao: str, perfil: str, alvo: Usuario) -> str | None:
    """A4/A5: pedido que já está satisfeito (ou impossível) não tem execução."""
    if acao == AcaoAcesso.CONCEDER:
        if alvo.is_active and alvo.perfil == perfil:
            return (
                f"{alvo} já tem o perfil {Perfil(perfil).label} ativo. "
                "A solicitação foi registrada como sem efeito."
            )
        return None
    if not alvo.is_active:
        return f"{alvo} já está sem acesso. A solicitação foi registrada como sem efeito."
    if alvo.perfil != perfil:
        return (
            f"{alvo} não tem o perfil {Perfil(perfil).label}. "
            "A solicitação foi registrada como sem efeito."
        )
    return None


def _criar_usuario_pendente(dados: dict, perfil: str) -> Usuario:
    """Cria a conta que nasce da solicitação: inativa e sem senha utilizável."""
    email = (dados.get("email") or "").strip().lower()
    nome = (dados.get("nome") or "").strip()
    if not nome:
        raise ValidationError("Informe o nome do novo usuário.")
    if not email or "@" not in email:
        raise ValidationError("Informe um e-mail válido para o novo usuário.")
    if Usuario.objects.filter(email__iexact=email).exists():
        raise ValidationError("Já existe um usuário com este e-mail.")

    primeiro, _, resto = nome.partition(" ")
    return Usuario.objects.create_user(
        username=_username_unico(email),
        email=email,
        password=None,
        first_name=primeiro[:150],
        last_name=resto[:150],
        perfil=perfil,
        is_active=False,
    )


def _username_unico(email: str) -> str:
    base = unicodedata.normalize("NFKD", email.split("@")[0])
    base = re.sub(r"[^a-z0-9._-]", "", base.encode("ascii", "ignore").decode())
    base = base or "usuario"
    candidato, numero = base, 1
    while Usuario.objects.filter(username=candidato).exists():
        numero += 1
        candidato = f"{base}{numero}"
    return candidato


# ---------------------------------------------------------------------------
# Execução (Suporte Técnico)
# ---------------------------------------------------------------------------


def executar_solicitacao(
    solicitacao: SolicitacaoAcesso, executor: Usuario
) -> dict:
    """Aplica a concessão/revogação. Devolve a senha temporária, se criada.

    A checagem de validade fica fora da transação: marcar como expirada e
    levantar o erro no mesmo bloco desfaria a própria marcação (A6).
    """
    if executor.perfil != Perfil.SUPORTE:
        raise PermissionDenied("Somente o Suporte Técnico executa (RN07).")
    if executor.pk == solicitacao.solicitante_id:
        raise PermissionDenied("Quem solicita não executa (RN08).")

    if solicitacao.criado_em < timezone.now() - timedelta(days=VALIDADE_DIAS):
        _marcar_expirada(solicitacao)
        raise ValidationError("Solicitação expirada; registre uma nova (A6).")

    return _executar(solicitacao, executor)


@transaction.atomic
def _executar(solicitacao: SolicitacaoAcesso, executor: Usuario) -> dict:
    solicitacao = SolicitacaoAcesso.objects.select_for_update().get(
        pk=solicitacao.pk
    )
    if solicitacao.status != StatusSolicitacao.PENDENTE:
        raise ValidationError(
            f"Esta solicitação já está {solicitacao.get_status_display().lower()}."
        )
    if solicitacao.criado_em < timezone.now() - timedelta(days=VALIDADE_DIAS):
        raise ValidationError("Solicitação expirada; registre uma nova (A6).")

    alvo = solicitacao.alvo
    senha_temporaria = None

    if solicitacao.acao == AcaoAcesso.CONCEDER:
        alvo.is_active = True
        alvo.perfil = solicitacao.perfil_solicitado
        alvo.acesso_expira_em = (
            timezone.now() + timedelta(days=solicitacao.prazo_dias)
            if solicitacao.perfil_solicitado == Perfil.OPERACIONAL
            else None
        )
        if solicitacao.perfil_solicitado == Perfil.INQUILINO:
            alvo.inquilino_vinculado = (
                solicitacao.inquilino_vinculado or alvo.inquilino_vinculado
            )
        if not alvo.has_usable_password():
            senha_temporaria = _senha_temporaria()
            alvo.set_password(senha_temporaria)
        alvo.save()
        evento = Evento.ACESSO_CONCEDIDO
    else:
        alvo.is_active = False
        alvo.acesso_expira_em = None
        alvo.save(update_fields=["is_active", "acesso_expira_em"])
        encerrar_sessoes(alvo)
        evento = Evento.ACESSO_REVOGADO

    solicitacao.status = StatusSolicitacao.CONCLUIDA
    solicitacao.executor = executor
    solicitacao.executado_em = timezone.now()
    solicitacao.save(update_fields=["status", "executor", "executado_em"])

    registrar_evento(
        usuario=executor,
        evento=evento,
        entidade="SolicitacaoAcesso",
        entidade_id=solicitacao.pk,
        detalhe={
            "protocolo": solicitacao.protocolo,
            "solicitante": solicitacao.solicitante.email,
            "executor": executor.email,
            "alvo": alvo.email,
            "acao": solicitacao.acao,
            "perfil": solicitacao.perfil_solicitado,
            "prazo_dias": solicitacao.prazo_dias,
            "senha_temporaria": bool(senha_temporaria),
        },
    )
    return {"senha_temporaria": senha_temporaria, "alvo": alvo}


@transaction.atomic
def recusar_solicitacao(
    solicitacao: SolicitacaoAcesso, executor: Usuario, motivo: str
) -> SolicitacaoAcesso:
    """A7: a recusa exige justificativa e fica registrada."""
    if executor.perfil != Perfil.SUPORTE:
        raise PermissionDenied("Somente o Suporte Técnico recusa (RN07).")
    if not (motivo or "").strip():
        raise ValidationError("Informe o motivo da recusa (A7).")

    solicitacao = SolicitacaoAcesso.objects.select_for_update().get(
        pk=solicitacao.pk
    )
    if solicitacao.status != StatusSolicitacao.PENDENTE:
        raise ValidationError(
            f"Esta solicitação já está {solicitacao.get_status_display().lower()}."
        )

    solicitacao.status = StatusSolicitacao.RECUSADA
    solicitacao.motivo_recusa = motivo.strip()
    solicitacao.executor = executor
    solicitacao.executado_em = timezone.now()
    solicitacao.save(
        update_fields=["status", "motivo_recusa", "executor", "executado_em"]
    )
    registrar_evento(
        usuario=executor,
        evento=Evento.ACESSO_RECUSADO,
        entidade="SolicitacaoAcesso",
        entidade_id=solicitacao.pk,
        detalhe={
            "protocolo": solicitacao.protocolo,
            "solicitante": solicitacao.solicitante.email,
            "executor": executor.email,
            "motivo": solicitacao.motivo_recusa,
        },
    )
    return solicitacao


# ---------------------------------------------------------------------------
# Prazos
# ---------------------------------------------------------------------------


def expirar_solicitacoes_vencidas() -> int:
    """A6: pendentes paradas além da validade viram ``Expirada``."""
    limite = timezone.now() - timedelta(days=VALIDADE_DIAS)
    vencidas = SolicitacaoAcesso.objects.filter(
        status=StatusSolicitacao.PENDENTE, criado_em__lt=limite
    )
    total = 0
    for solicitacao in vencidas:
        _marcar_expirada(solicitacao)
        total += 1
    return total


def _marcar_expirada(solicitacao: SolicitacaoAcesso) -> None:
    solicitacao.status = StatusSolicitacao.EXPIRADA
    solicitacao.executado_em = timezone.now()
    solicitacao.save(update_fields=["status", "executado_em"])
    registrar_evento(
        evento=Evento.SOLICITACAO_EXPIRADA,
        entidade="SolicitacaoAcesso",
        entidade_id=solicitacao.pk,
        detalhe={"protocolo": solicitacao.protocolo},
    )


def expirar_acessos_vencidos() -> int:
    """RN09: o prazo do Operacional é levado a sério — a conta é desligada."""
    agora = timezone.now()
    vencidos = Usuario.objects.filter(
        is_active=True, acesso_expira_em__lte=agora
    )
    total = 0
    for usuario in vencidos:
        usuario.is_active = False
        usuario.acesso_expira_em = None
        usuario.save(update_fields=["is_active", "acesso_expira_em"])
        encerrar_sessoes(usuario)
        registrar_evento(
            evento=Evento.ACESSO_EXPIRADO,
            entidade="Usuario",
            entidade_id=usuario.pk,
            detalhe={"email": usuario.email, "perfil": usuario.perfil},
        )
        total += 1
    return total


def encerrar_sessoes(usuario: Usuario) -> int:
    """Derruba as sessões abertas do usuário-alvo (A8).

    As sessões do Django são registros no banco; sem isso o navegador
    continuaria autenticado até o cookie expirar.
    """
    encerradas = 0
    for sessao in Session.objects.filter(expire_date__gte=timezone.now()):
        try:
            dados = sessao.get_decoded()
        except Exception:  # sessão corrompida não deve derrubar a revogação
            continue
        if str(usuario.pk) == dados.get("_auth_user_id"):
            sessao.delete()
            encerradas += 1
    return encerradas
