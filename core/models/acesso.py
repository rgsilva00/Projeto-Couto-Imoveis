"""Solicitação de concessão/revogação de acesso (CU-02).

O Gestor apenas solicita; quem executa é o Suporte Técnico (RN07). A
constraint de executor ≠ solicitante e a exigência de prazo para o perfil
Operacional são garantidas pelo banco (RN08, RN09).
"""

from __future__ import annotations

from django.db import models

from core.choices import AcaoAcesso, Perfil, StatusSolicitacao
from core.models.base import TimeStampedModel


class SolicitacaoAcesso(TimeStampedModel):
    solicitante = models.ForeignKey(
        "core.Usuario",
        verbose_name="solicitante",
        on_delete=models.PROTECT,
        related_name="solicitacoes_feitas",
    )
    alvo = models.ForeignKey(
        "core.Usuario",
        verbose_name="alvo",
        on_delete=models.PROTECT,
        related_name="solicitacoes_recebidas",
    )
    acao = models.CharField("ação", max_length=10, choices=AcaoAcesso.choices)
    perfil_solicitado = models.CharField(
        "perfil solicitado", max_length=20, choices=Perfil.choices
    )
    prazo_dias = models.PositiveIntegerField("prazo (dias)", null=True, blank=True)
    justificativa = models.TextField("justificativa")
    motivo_recusa = models.TextField("motivo da recusa", blank=True, default="")
    inquilino_vinculado = models.ForeignKey(
        "core.Inquilino",
        verbose_name="inquilino vinculado",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="solicitacoes_acesso",
        help_text="Obrigatório ao conceder o perfil Inquilino.",
    )
    status = models.CharField(
        "status",
        max_length=15,
        choices=StatusSolicitacao.choices,
        default=StatusSolicitacao.PENDENTE,
    )
    executor = models.ForeignKey(
        "core.Usuario",
        verbose_name="executor",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="solicitacoes_executadas",
    )
    executado_em = models.DateTimeField("executado em", null=True, blank=True)

    class Meta:
        verbose_name = "solicitação de acesso"
        verbose_name_plural = "solicitações de acesso"
        ordering = ["-criado_em"]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(solicitante=models.F("executor")),
                name="ck_solicitante_diferente_executor",
                violation_error_message=(
                    "Quem solicita não pode ser quem executa (RN08)."
                ),
            ),
            models.CheckConstraint(
                condition=(
                    ~(
                        models.Q(perfil_solicitado="OPERACIONAL")
                        & models.Q(acao="CONCEDER")
                    )
                    | models.Q(prazo_dias__isnull=False)
                ),
                name="ck_prazo_obrigatorio_operacional",
                violation_error_message=(
                    "Conceder o perfil Operacional exige prazo em dias (RN09)."
                ),
            ),
        ]
        indexes = [
            models.Index(fields=["status", "criado_em"], name="ix_solicitacao_status"),
        ]

    def __str__(self) -> str:
        return f"{self.get_acao_display()} · {self.alvo} · {self.get_status_display()}"

    @property
    def protocolo(self) -> str:
        """Identificador curto que o Gestor recebe ao registrar o pedido."""
        return f"SOL-{self.pk:04d}"
