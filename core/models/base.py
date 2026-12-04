"""Modelos abstratos reutilizados por todo o domínio (§8.4.3.2)."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """Carimba criação e última alteração — sem repetir em cada tabela."""

    criado_em = models.DateTimeField("criado em", auto_now_add=True)
    atualizado_em = models.DateTimeField("atualizado em", auto_now=True)

    class Meta:
        abstract = True


class SoftDeleteQuerySet(models.QuerySet):
    """Exclusão lógica: o registro sai das listas, o histórico fica (RN10)."""

    def delete(self):
        return self.update(excluido=True, excluido_em=timezone.now())

    def hard_delete(self):
        return super().delete()


class SoftDeleteManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    """Manager padrão: esconde o que foi arquivado."""

    def get_queryset(self):
        return super().get_queryset().filter(excluido=False)


class SoftDeleteModel(models.Model):
    """Base para entidades que nunca são apagadas de verdade."""

    excluido = models.BooleanField("excluído", default=False)
    excluido_em = models.DateTimeField("excluído em", null=True, blank=True)

    objects = SoftDeleteManager()
    all_objects = models.Manager.from_queryset(SoftDeleteQuerySet)()

    class Meta:
        abstract = True

    def delete(self, *args, **kwargs):
        self.excluido = True
        self.excluido_em = timezone.now()
        self.save(update_fields=["excluido", "excluido_em", "atualizado_em"])

    def restaurar(self):
        self.excluido = False
        self.excluido_em = None
        self.save(update_fields=["excluido", "excluido_em", "atualizado_em"])


def garantir_unico_entre_arquivados(
    model, campo: str, valor, pk=None, mensagem: str | None = None
) -> None:
    """A unicidade do banco também vale para o que está arquivado (RN10).

    O ``validate_unique`` do Django olha o manager padrão, que esconde os
    arquivados. Sem esta checagem, recadastrar um documento arquivado
    estouraria a constraint do banco em vez de mostrar um erro no campo.
    """
    if not valor:
        return
    consulta = model.all_objects.filter(**{campo: valor, "excluido": True})
    if pk:
        consulta = consulta.exclude(pk=pk)
    if consulta.exists():
        raise ValidationError(
            {
                campo: ValidationError(
                    mensagem
                    or "Já existe um cadastro arquivado com este documento. "
                    "Restaure-o antes de reutilizar.",
                    code="unique",
                )
            }
        )
