"""Validação e formatação de CPF e CNPJ (EU-01).

Sem dependência externa: o dígito verificador é calculado aqui. O valor é
armazenado no formato canônico (``000.000.000-00`` / ``00.000.000/0000-00``),
o que evita que o mesmo documento entre duas vezes escrito de formas
diferentes — a unicidade do banco só compara texto.
"""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError

__all__ = [
    "apenas_digitos",
    "cpf_valido",
    "cnpj_valido",
    "documento_valido",
    "formatar_cpf",
    "formatar_cnpj",
    "normalizar_documento",
    "validar_cpf",
    "validar_cnpj",
    "validar_documento",
]


def apenas_digitos(valor: str | None) -> str:
    return re.sub(r"\D", "", valor or "")


def _digitos_verificadores(base: str, pesos: list[int]) -> str:
    soma = sum(int(digito) * peso for digito, peso in zip(base, pesos))
    resto = soma % 11
    return "0" if resto < 2 else str(11 - resto)


def cpf_valido(valor: str | None) -> bool:
    """Confere tamanho, repetição e os dois dígitos verificadores."""
    digitos = apenas_digitos(valor)
    if len(digitos) != 11 or len(set(digitos)) == 1:
        return False

    primeiro = _digitos_verificadores(digitos[:9], list(range(10, 1, -1)))
    segundo = _digitos_verificadores(digitos[:10], list(range(11, 1, -1)))
    return digitos[9:] == primeiro + segundo


def cnpj_valido(valor: str | None) -> bool:
    digitos = apenas_digitos(valor)
    if len(digitos) != 14 or len(set(digitos)) == 1:
        return False

    pesos_1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    pesos_2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    primeiro = _digitos_verificadores(digitos[:12], pesos_1)
    segundo = _digitos_verificadores(digitos[:13], pesos_2)
    return digitos[12:] == primeiro + segundo


def documento_valido(valor: str | None) -> bool:
    """Locador pode ser pessoa física (CPF) ou jurídica (CNPJ)."""
    return cpf_valido(valor) or cnpj_valido(valor)


def formatar_cpf(valor: str | None) -> str:
    digitos = apenas_digitos(valor)
    if len(digitos) != 11:
        return (valor or "").strip()
    return f"{digitos[:3]}.{digitos[3:6]}.{digitos[6:9]}-{digitos[9:]}"


def formatar_cnpj(valor: str | None) -> str:
    digitos = apenas_digitos(valor)
    if len(digitos) != 14:
        return (valor or "").strip()
    return (
        f"{digitos[:2]}.{digitos[2:5]}.{digitos[5:8]}/"
        f"{digitos[8:12]}-{digitos[12:]}"
    )


def normalizar_documento(valor: str | None) -> str:
    """Formata quando o tamanho permite; senão devolve o texto aparado.

    Não levanta erro: quem decide se o documento é válido são os validadores.
    Assim o formulário pode mostrar o valor digitado junto da mensagem.
    """
    digitos = apenas_digitos(valor)
    if len(digitos) == 11:
        return formatar_cpf(digitos)
    if len(digitos) == 14:
        return formatar_cnpj(digitos)
    return (valor or "").strip()


def validar_cpf(valor: str) -> None:
    if not cpf_valido(valor):
        raise ValidationError(
            "CPF inválido. Confira os 11 dígitos e o dígito verificador.",
            code="cpf_invalido",
        )


def validar_cnpj(valor: str) -> None:
    if not cnpj_valido(valor):
        raise ValidationError(
            "CNPJ inválido. Confira os 14 dígitos e os dígitos verificadores.",
            code="cnpj_invalido",
        )


def validar_documento(valor: str) -> None:
    if not documento_valido(valor):
        raise ValidationError(
            "CPF ou CNPJ inválido. Confira os dígitos verificadores.",
            code="documento_invalido",
        )
