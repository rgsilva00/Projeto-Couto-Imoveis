"""Pessoas que figuram nos contratos: inquilinos e locadores.

Inquilino é separado de Usuario de propósito (§8.4.2.4): o contrato existe
sem que a pessoa tenha login. Só quando o acesso é concedido é que
``Usuario.inquilino_vinculado`` aponta para cá.
"""

from __future__ import annotations

from django.db import models

from core.models.base import (
    SoftDeleteModel,
    TimeStampedModel,
    garantir_unico_entre_arquivados,
)
from core.validators import normalizar_documento, validar_cpf, validar_documento


class Inquilino(TimeStampedModel, SoftDeleteModel):
    nome = models.CharField("nome", max_length=150)
    cpf = models.CharField(
        "CPF", max_length=14, unique=True, validators=[validar_cpf]
    )
    endereco = models.TextField("endereço")
    contato = models.CharField("contato", max_length=60, blank=True)

    class Meta:
        verbose_name = "inquilino"
        verbose_name_plural = "inquilinos"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome

    def clean(self):
        super().clean()
        self.cpf = normalizar_documento(self.cpf)
        garantir_unico_entre_arquivados(
            type(self),
            "cpf",
            self.cpf,
            self.pk,
            "Já existe um cadastro arquivado com este CPF. Restaure-o antes de reutilizar.",
        )


class Locador(TimeStampedModel, SoftDeleteModel):
    nome = models.CharField("nome", max_length=150)
    cpf_cnpj = models.CharField(
        "CPF/CNPJ", max_length=18, unique=True, validators=[validar_documento]
    )
    endereco = models.TextField("endereço")
    contato = models.CharField("contato", max_length=60, blank=True)

    class Meta:
        verbose_name = "locador"
        verbose_name_plural = "locadores"
        ordering = ["nome"]

    def __str__(self) -> str:
        return self.nome

    def clean(self):
        super().clean()
        self.cpf_cnpj = normalizar_documento(self.cpf_cnpj)
        garantir_unico_entre_arquivados(
            type(self),
            "cpf_cnpj",
            self.cpf_cnpj,
            self.pk,
            "Já existe um cadastro arquivado com este CPF/CNPJ. Restaure-o antes de reutilizar.",
        )
