"""Modelos do app ``core``, separados por módulo (§8.4.3.1).

A ordem de importação segue §8.4.6: Usuario; pessoas e imóveis; contrato,
partes e documentos (agrupados na mesma migração, pois só dependem de
Usuario e Imovel); acesso; auditoria.
"""

from core.models.usuario import Usuario
from core.models.pessoas import Inquilino, Locador
from core.models.imovel import Imovel
from core.models.contrato import Contrato, ContratoParte, DocumentoGerado
from core.models.acesso import SolicitacaoAcesso
from core.models.auditoria import LogAuditoria

__all__ = [
    "Usuario",
    "Inquilino",
    "Locador",
    "Imovel",
    "Contrato",
    "ContratoParte",
    "DocumentoGerado",
    "SolicitacaoAcesso",
    "LogAuditoria",
]
