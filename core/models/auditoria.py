"""Log de auditoria — somente inserção (§8.4.3.3).

Nem admin, nem shell, nem service alteram ou apagam um registro. As duas
travas abaixo cobrem ``save()`` e ``delete()``; o admin é somente leitura.
"""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models


class LogAuditoria(models.Model):
    usuario = models.ForeignKey(
        "core.Usuario",
        verbose_name="usuário",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="logs",
        help_text="Nulo para eventos de sistema.",
    )
    evento = models.CharField("evento", max_length=60)
    entidade = models.CharField("entidade", max_length=60)
    entidade_id = models.PositiveIntegerField("id da entidade")
    detalhe = models.JSONField("detalhe", default=dict, blank=True)
    criado_em = models.DateTimeField("criado em", auto_now_add=True)

    class Meta:
        verbose_name = "log de auditoria"
        verbose_name_plural = "logs de auditoria"
        ordering = ["-criado_em"]
        indexes = [
            models.Index(fields=["evento", "criado_em"], name="ix_log_evento"),
        ]

    def __str__(self) -> str:
        return f"{self.evento} · {self.entidade}#{self.entidade_id}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("Log de auditoria é somente inserção.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Log de auditoria não pode ser apagado.")
