"""Registro de eventos de auditoria (RN06).

Um único ponto de escrita evita que cada view invente o formato do evento.
``LogAuditoria`` é somente inserção: nada aqui atualiza ou apaga.
"""

from __future__ import annotations

from core.models import LogAuditoria


class Evento:
    """Nomes canônicos — strings estáveis que a consulta e o admin usam."""

    LOGIN_SUCESSO = "LOGIN_SUCESSO"
    LOGIN_FALHA = "LOGIN_FALHA"
    LOGIN_REVOGADO = "LOGIN_REVOGADO"
    LOGOUT = "LOGOUT"
    ACESSO_NEGADO = "ACESSO_NEGADO"
    CADASTRO_CRIADO = "CADASTRO_CRIADO"
    CADASTRO_ATUALIZADO = "CADASTRO_ATUALIZADO"
    CADASTRO_ARQUIVADO = "CADASTRO_ARQUIVADO"
    CONTRATO_GERADO = "CONTRATO_GERADO"
    CONTRATO_NOVA_VERSAO = "CONTRATO_NOVA_VERSAO"
    DOCUMENTO_ACESSADO = "DOCUMENTO_ACESSADO"
    DOCUMENTO_INTEGRIDADE_FALHA = "DOCUMENTO_INTEGRIDADE_FALHA"
    ACESSO_SOLICITADO = "ACESSO_SOLICITADO"
    ACESSO_CONCEDIDO = "ACESSO_CONCEDIDO"
    ACESSO_REVOGADO = "ACESSO_REVOGADO"
    ACESSO_RECUSADO = "ACESSO_RECUSADO"
    ACESSO_EXPIRADO = "ACESSO_EXPIRADO"
    SOLICITACAO_EXPIRADA = "SOLICITACAO_EXPIRADA"


def registrar_evento(
    *,
    evento: str,
    entidade: str = "Sistema",
    entidade_id: int = 0,
    usuario=None,
    detalhe: dict | None = None,
) -> LogAuditoria:
    """Grava um evento. ``entidade_id=0`` representa eventos sem registro."""
    return LogAuditoria.objects.create(
        usuario=usuario if getattr(usuario, "is_authenticated", False) else None,
        evento=evento,
        entidade=entidade,
        entidade_id=entidade_id,
        detalhe=detalhe or {},
    )


def contexto_da_requisicao(request) -> dict:
    """Dados de apoio para a trilha: de onde e com qual cliente."""
    encaminhado = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = encaminhado.split(",")[0].strip() if encaminhado else request.META.get("REMOTE_ADDR", "")
    return {
        "ip": ip or None,
        "metodo": request.method,
        "rota": request.path,
        "user_agent": request.META.get("HTTP_USER_AGENT", "")[:200] or None,
    }
