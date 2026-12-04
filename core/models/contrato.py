"""Contrato, suas partes e os documentos gerados.

A imutabilidade (RN01) é garantida no ``save()``: depois da primeira
geração, qualquer tentativa de alterar o registro falha — inclusive pelo
admin e pelo shell. ``QuerySet.update()`` não passa por ``save()``; por
isso só a camada de serviços escreve em ``Contrato`` (§8.4.4.1).
"""

from __future__ import annotations

import hashlib

from django.core.exceptions import ValidationError
from django.db import models

from core.choices import StatusContrato, TipoParte
from core.managers import ContratoQuerySet
from core.models.base import TimeStampedModel


class Contrato(TimeStampedModel):
    numero = models.CharField("número", max_length=20, unique=True)
    imovel = models.ForeignKey(
        "core.Imovel",
        verbose_name="imóvel",
        on_delete=models.PROTECT,
        related_name="contratos",
    )
    vigencia_inicio = models.DateField("início da vigência")
    vigencia_fim = models.DateField("fim da vigência")
    valor = models.DecimalField("valor mensal", max_digits=12, decimal_places=2)
    status = models.CharField(
        "status",
        max_length=20,
        choices=StatusContrato.choices,
        default=StatusContrato.RASCUNHO,
    )
    versao_atual = models.PositiveIntegerField("versão atual", default=1)
    imutavel = models.BooleanField("imutável", default=False)
    criado_por = models.ForeignKey(
        "core.Usuario",
        verbose_name="criado por",
        on_delete=models.PROTECT,
        related_name="contratos_criados",
    )

    objects = ContratoQuerySet.as_manager()
    all_objects = models.Manager()

    class Meta:
        verbose_name = "contrato"
        verbose_name_plural = "contratos"
        ordering = ["-criado_em"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(vigencia_fim__gt=models.F("vigencia_inicio")),
                name="ck_contrato_vigencia_valida",
                violation_error_message="O fim da vigência deve ser posterior ao início.",
            ),
            models.CheckConstraint(
                condition=models.Q(valor__gte=0),
                name="ck_contrato_valor_nao_negativo",
                violation_error_message="O valor não pode ser negativo.",
            ),
        ]
        indexes = [
            models.Index(fields=["status"], name="ix_contrato_status"),
            models.Index(fields=["vigencia_fim"], name="ix_contrato_vigencia_fim"),
            models.Index(fields=["imovel", "status"], name="ix_contrato_imovel_status"),
        ]

    def __str__(self) -> str:
        return f"{self.numero} · {self.imovel}"

    def clean(self):
        if self.vigencia_inicio and self.vigencia_fim:
            if self.vigencia_fim <= self.vigencia_inicio:
                raise ValidationError(
                    {"vigencia_fim": "O fim da vigência deve ser posterior ao início."}
                )
        if self.valor is not None and self.valor < 0:
            raise ValidationError({"valor": "O valor não pode ser negativo."})

    def save(self, *args, **kwargs):
        if self.pk and Contrato.objects.filter(pk=self.pk, imutavel=True).exists():
            raise ValidationError(
                "Contrato gerado é imutável. Gere uma nova versão (RN01)."
            )
        return super().save(*args, **kwargs)


class ContratoParte(models.Model):
    """Vínculo N:N entre contrato e uma pessoa, com o papel explícito.

    A constraint ``ck_parte_tipo_coerente`` impede o erro silencioso de
    gravar um locador marcado como inquilino — erro que só apareceria no
    contrato impresso (§8.4.3.3).
    """

    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="partes"
    )
    tipo_parte = models.CharField("tipo de parte", max_length=20, choices=TipoParte.choices)
    inquilino = models.ForeignKey(
        "core.Inquilino",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="partes",
    )
    locador = models.ForeignKey(
        "core.Locador",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="partes",
    )

    class Meta:
        verbose_name = "parte do contrato"
        verbose_name_plural = "partes do contrato"
        ordering = ["tipo_parte", "pk"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(
                        tipo_parte="INQUILINO",
                        inquilino__isnull=False,
                        locador__isnull=True,
                    )
                    | models.Q(
                        tipo_parte="LOCADOR",
                        locador__isnull=False,
                        inquilino__isnull=True,
                    )
                ),
                name="ck_parte_tipo_coerente",
                violation_error_message=(
                    "A parte precisa ter exatamente uma pessoa coerente com o tipo."
                ),
            ),
            models.UniqueConstraint(
                fields=["contrato", "inquilino"], name="uq_parte_inquilino"
            ),
            models.UniqueConstraint(
                fields=["contrato", "locador"], name="uq_parte_locador"
            ),
        ]

    def __str__(self) -> str:
        pessoa = self.inquilino or self.locador
        return f"{self.get_tipo_parte_display()} · {pessoa}"

    def clean(self):
        if self.tipo_parte == TipoParte.INQUILINO:
            if not self.inquilino or self.locador:
                raise ValidationError(
                    "Parte do tipo Inquilino exige o inquilino e não aceita locador."
                )
        elif self.tipo_parte == TipoParte.LOCADOR:
            if not self.locador or self.inquilino:
                raise ValidationError(
                    "Parte do tipo Locador exige o locador e não aceita inquilino."
                )
        else:
            raise ValidationError({"tipo_parte": "Tipo de parte inválido."})


class DocumentoGerado(models.Model):
    """O PDF efetivamente entregue, guardado no banco (disco do Render é efêmero).

    O ``conteudo`` é ``editable=False`` para o admin não carregar megabytes
    em formulário; a leitura continua disponível via ORM.
    """

    contrato = models.ForeignKey(
        Contrato, on_delete=models.CASCADE, related_name="documentos"
    )
    versao = models.PositiveIntegerField("versão")
    nome_arquivo = models.CharField("nome do arquivo", max_length=120)
    hash_sha256 = models.CharField("hash SHA-256", max_length=64)
    conteudo = models.BinaryField("conteúdo", editable=False)
    gerado_por = models.ForeignKey(
        "core.Usuario",
        verbose_name="gerado por",
        on_delete=models.PROTECT,
        related_name="documentos_gerados",
    )
    gerado_em = models.DateTimeField("gerado em", auto_now_add=True)

    class Meta:
        verbose_name = "documento gerado"
        verbose_name_plural = "documentos gerados"
        ordering = ["contrato", "-versao"]
        constraints = [
            models.UniqueConstraint(
                fields=["contrato", "versao"], name="uq_doc_versao"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.nome_arquivo} (v{self.versao})"

    @property
    def tamanho_bytes(self) -> int:
        return len(self.conteudo or b"")

    def verificar_integridade(self) -> bool:
        """Confere se o conteúdo ainda corresponde ao hash gravado."""
        return hashlib.sha256(self.conteudo or b"").hexdigest() == self.hash_sha256
