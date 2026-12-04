"""QuerySets com regra de negócio (§8.4.4).

RN02 (visibilidade por vínculo) mora aqui: filtrar no Python da view não é
controle de acesso — o queryset é que precisa ser incapaz de devolver o que
o usuário não pode ver.
"""

from __future__ import annotations

from django.db import models

from core.choices import Perfil


class ContratoQuerySet(models.QuerySet):
    def para_usuario(self, usuario):
        """Contratos que o usuário pode ver, conforme o perfil (RN02).

        * Gestor e Operacional: todos.
        * Inquilino: apenas os contratos em que é parte.
        * Suporte Técnico: nenhum — administra acesso, não contrato.
        * Anônimo ou perfil desconhecido: nenhum.
        """
        if usuario is None or not getattr(usuario, "is_authenticated", False):
            return self.none()

        perfil = getattr(usuario, "perfil", None)

        if perfil in {Perfil.GESTOR, Perfil.OPERACIONAL}:
            return self

        if perfil == Perfil.INQUILINO:
            if not usuario.inquilino_vinculado_id:
                return self.none()
            return self.filter(
                partes__tipo_parte="INQUILINO",
                partes__inquilino_id=usuario.inquilino_vinculado_id,
            ).distinct()

        return self.none()

    def vigentes(self):
        return self.filter(status="VIGENTE")

    def vencidos(self):
        return self.filter(status="VENCIDO")
