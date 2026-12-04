"""Cadastro de inquilinos, locadores e imóveis (Etapa 4).

Concentra o que a view não deve decidir sozinha: qual modelo cada aba usa,
como a lista é filtrada, o momento de auditar e a exclusão lógica (RN10).
A validação de CPF/CNPJ fica nos modelos e nos formulários.
"""

from __future__ import annotations

from django.db import transaction
from django.db.models import Q

from core.auditoria import Evento, registrar_evento
from core.forms import ImovelForm, InquilinoForm, LocadorForm
from core.models import Imovel, Inquilino, Locador
from core.validators import normalizar_documento

TIPOS = {
    "inquilino": {
        "model": Inquilino,
        "form": InquilinoForm,
        "singular": "Inquilino",
        "plural": "Inquilinos",
        "documento": "cpf",
        "colunas": ("Nome", "CPF", "Contato"),
        "campos": (("nome", 12), ("cpf", 6), ("contato", 6), ("endereco", 12)),
        "busca": ("nome", "cpf", "contato"),
    },
    "locador": {
        "model": Locador,
        "form": LocadorForm,
        "singular": "Locador",
        "plural": "Locadores",
        "documento": "cpf_cnpj",
        "colunas": ("Nome", "CPF / CNPJ", "Contato"),
        "campos": (
            ("nome", 12),
            ("cpf_cnpj", 6),
            ("contato", 6),
            ("endereco", 12),
        ),
        "busca": ("nome", "cpf_cnpj", "contato"),
    },
    "imovel": {
        "model": Imovel,
        "form": ImovelForm,
        "singular": "Imóvel",
        "plural": "Imóveis",
        "documento": None,
        "colunas": ("Endereço", "Tipo", "Matrícula"),
        "campos": (("endereco", 12), ("tipo", 6), ("matricula", 6)),
        "busca": ("endereco", "matricula"),
    },
}

CHAVE_PADRAO = "inquilino"


def configuracao(tipo: str) -> dict:
    return TIPOS.get(tipo, TIPOS[CHAVE_PADRAO])


def listar(tipo: str, termo: str = ""):
    """Só os ativos: o manager padrão já esconde os arquivados (RN10)."""
    config = configuracao(tipo)
    consulta = config["model"].objects.all()
    if termo:
        # O documento é guardado formatado; buscar só os dígitos também deve
        # encontrar. Normalizar o termo resolve sem criar uma coluna extra.
        termos = {termo, normalizar_documento(termo)}
        filtro = Q()
        for campo in config["busca"]:
            for valor in termos:
                filtro |= Q(**{f"{campo}__icontains": valor})
        consulta = consulta.filter(filtro)
    return consulta


def linha(tipo: str, registro) -> dict:
    """Adapta o modelo à tabela, sem espalhar ``if`` pelo template."""
    if tipo == "imovel":
        valores = [
            registro.endereco,
            registro.get_tipo_display(),
            registro.matricula,
        ]
    elif tipo == "locador":
        valores = [registro.nome, registro.cpf_cnpj, registro.contato or "—"]
    else:
        valores = [registro.nome, registro.cpf, registro.contato or "—"]

    return {"id": registro.pk, "principal": valores[0], "valores": valores}


def linhas(tipo: str, termo: str = "") -> list[dict]:
    return [linha(tipo, registro) for registro in listar(tipo, termo)]


def buscar_documento(tipo: str, valor: str | None):
    """Acha o cadastro que está bloqueando a unicidade, inclusive arquivado.

    A busca considera o texto digitado e a forma canônica: ``12345678909`` e
    ``123.456.789-09`` são o mesmo CPF.
    """
    config = configuracao(tipo)
    campo = config["documento"]
    if not campo or not valor:
        return None

    texto = valor.strip()
    normalizado = normalizar_documento(texto)
    filtro = Q(**{campo: texto})
    if normalizado and normalizado != texto:
        filtro |= Q(**{campo: normalizado})

    return config["model"].all_objects.filter(filtro).first()


@transaction.atomic
def salvar(form, tipo: str, usuario):
    """Persiste e audita. Devolve ``(registro, criado)``."""
    criado = form.instance.pk is None
    alterados = list(form.changed_data)
    registro = form.save()

    evento = Evento.CADASTRO_CRIADO if criado else Evento.CADASTRO_ATUALIZADO
    detalhe = {"nome": str(registro)}
    if alterados:
        detalhe["campos"] = alterados

    registrar_evento(
        usuario=usuario,
        evento=evento,
        entidade=configuracao(tipo)["model"].__name__,
        entidade_id=registro.pk,
        detalhe=detalhe,
    )
    return registro, criado


@transaction.atomic
def arquivar(registro, tipo: str, usuario) -> None:
    """Exclusão lógica: sai da lista, o histórico permanece (RN10)."""
    registro.delete()
    registrar_evento(
        usuario=usuario,
        evento=Evento.CADASTRO_ARQUIVADO,
        entidade=configuracao(tipo)["model"].__name__,
        entidade_id=registro.pk,
        detalhe={"nome": str(registro)},
    )
