"""O bem locado."""

from __future__ import annotations

from django.db import models

from core.choices import TipoImovel
from core.models.base import (
    SoftDeleteModel,
    TimeStampedModel,
    garantir_unico_entre_arquivados,
)


class Imovel(TimeStampedModel, SoftDeleteModel):
    endereco = models.TextField("endereço")
    tipo = models.CharField(
        "tipo", max_length=20, choices=TipoImovel.choices, default=TipoImovel.RESIDENCIAL
    )
    matricula = models.CharField("matrícula", max_length=40, unique=True)

    class Meta:
        verbose_name = "imóvel"
        verbose_name_plural = "imóveis"
        ordering = ["endereco"]

    def __str__(self) -> str:
        return self.endereco

    def clean(self):
        super().clean()
        self.endereco = (self.endereco or "").strip()
        self.matricula = (self.matricula or "").strip()
        garantir_unico_entre_arquivados(
            type(self),
            "matricula",
            self.matricula,
            self.pk,
            "Já existe um imóvel arquivado com esta matrícula. Restaure-o antes de reutilizar.",
        )
