"""Enums do domínio (§8.4.3.4).

Todos usam ``models.TextChoices``: o valor gravado é o rótulo em maiúsculas,
o que mantém as constraints de banco legíveis e estáveis mesmo se o texto
exibido mudar.
"""

from __future__ import annotations

from django.db import models


class Perfil(models.TextChoices):
    GESTOR = "GESTOR", "Gestor"
    OPERACIONAL = "OPERACIONAL", "Operacional"
    SUPORTE = "SUPORTE", "Suporte Técnico"
    INQUILINO = "INQUILINO", "Inquilino"


class TipoParte(models.TextChoices):
    LOCADOR = "LOCADOR", "Locador"
    INQUILINO = "INQUILINO", "Inquilino"


class TipoImovel(models.TextChoices):
    RESIDENCIAL = "RESIDENCIAL", "Residencial"
    COMERCIAL = "COMERCIAL", "Comercial"
    GALPAO = "GALPAO", "Galpão"


class StatusContrato(models.TextChoices):
    RASCUNHO = "RASCUNHO", "Rascunho"
    GERADO = "GERADO", "Gerado"
    VIGENTE = "VIGENTE", "Vigente"
    VENCIDO = "VENCIDO", "Vencido"
    ENCERRADO = "ENCERRADO", "Encerrado"


class AcaoAcesso(models.TextChoices):
    CONCEDER = "CONCEDER", "Conceder"
    REVOGAR = "REVOGAR", "Revogar"


class StatusSolicitacao(models.TextChoices):
    PENDENTE = "PENDENTE", "Pendente"
    CONCLUIDA = "CONCLUIDA", "Concluída"
    RECUSADA = "RECUSADA", "Recusada"
    EXPIRADA = "EXPIRADA", "Expirada"
    SEM_EFEITO = "SEM_EFEITO", "Sem efeito"
