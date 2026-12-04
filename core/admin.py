"""Admin do Django — apoio técnico, não a interface do produto.

Contrato, documento e log são somente leitura: quem muda contrato é o
serviço de geração (RN01) e quem escreve log é a auditoria (RN06). O admin
existe para inspeção e para os cadastros simples.
"""

from __future__ import annotations

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from core.models import (
    Contrato,
    ContratoParte,
    DocumentoGerado,
    Imovel,
    Inquilino,
    Locador,
    LogAuditoria,
    SolicitacaoAcesso,
    Usuario,
)

admin.site.site_header = "Couto Imóveis · Administração"
admin.site.site_title = "Couto Imóveis"
admin.site.index_title = "Apoio técnico"


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "email", "perfil", "is_active", "is_staff")
    list_filter = ("perfil", "is_active", "is_staff")
    search_fields = ("username", "email", "first_name", "last_name")
    fieldsets = UserAdmin.fieldsets + (
        (
            "Perfil e vínculo",
            {"fields": ("perfil", "inquilino_vinculado")},
        ),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Perfil e vínculo",
            {"fields": ("email", "perfil", "inquilino_vinculado")},
        ),
    )


class ArquivavelAdmin(admin.ModelAdmin):
    """Mostra também os arquivados e permite arquivar/restaurar em lote."""

    actions = ("arquivar", "restaurar")

    def get_queryset(self, request):
        return self.model.all_objects.get_queryset()

    def get_actions(self, request):
        # A ação padrão "excluir selecionados" só confundiria: aqui exclusão
        # é sempre lógica e tem ação com nome explícito.
        actions = super().get_actions(request)
        actions.pop("delete_selected", None)
        return actions

    @admin.action(description="Arquivar selecionados (exclusão lógica)")
    def arquivar(self, request, queryset):
        total = queryset.count()
        queryset.delete()
        self.message_user(request, f"{total} registro(s) arquivado(s).")

    @admin.action(description="Restaurar selecionados")
    def restaurar(self, request, queryset):
        total = queryset.update(excluido=False, excluido_em=None)
        self.message_user(request, f"{total} registro(s) restaurado(s).")


@admin.register(Inquilino)
class InquilinoAdmin(ArquivavelAdmin):
    list_display = ("nome", "cpf", "contato", "excluido", "criado_em")
    list_filter = ("excluido",)
    search_fields = ("nome", "cpf", "contato")


@admin.register(Locador)
class LocadorAdmin(ArquivavelAdmin):
    list_display = ("nome", "cpf_cnpj", "contato", "excluido", "criado_em")
    list_filter = ("excluido",)
    search_fields = ("nome", "cpf_cnpj", "contato")


@admin.register(Imovel)
class ImovelAdmin(ArquivavelAdmin):
    list_display = ("endereco", "tipo", "matricula", "excluido")
    list_filter = ("tipo", "excluido")
    search_fields = ("endereco", "matricula")


class ContratoParteInline(admin.TabularInline):
    model = ContratoParte
    extra = 0
    can_delete = False
    readonly_fields = ("tipo_parte", "inquilino", "locador")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Contrato)
class ContratoAdmin(admin.ModelAdmin):
    list_display = (
        "numero",
        "imovel",
        "vigencia_inicio",
        "vigencia_fim",
        "valor",
        "status",
        "versao_atual",
        "imutavel",
    )
    list_filter = ("status", "imutavel")
    search_fields = ("numero", "imovel__endereco")
    date_hierarchy = "vigencia_inicio"
    inlines = (ContratoParteInline,)
    readonly_fields = (
        "numero",
        "imovel",
        "vigencia_inicio",
        "vigencia_fim",
        "valor",
        "status",
        "versao_atual",
        "imutavel",
        "criado_por",
        "criado_em",
        "atualizado_em",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DocumentoGerado)
class DocumentoGeradoAdmin(admin.ModelAdmin):
    list_display = ("nome_arquivo", "contrato", "versao", "tamanho_bytes", "gerado_em")
    list_filter = ("versao",)
    search_fields = ("nome_arquivo", "contrato__numero", "hash_sha256")
    readonly_fields = (
        "contrato",
        "versao",
        "nome_arquivo",
        "hash_sha256",
        "tamanho_bytes",
        "gerado_por",
        "gerado_em",
    )
    exclude = ("conteudo",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(SolicitacaoAcesso)
class SolicitacaoAcessoAdmin(admin.ModelAdmin):
    list_display = (
        "solicitante",
        "alvo",
        "acao",
        "perfil_solicitado",
        "prazo_dias",
        "status",
        "executor",
        "criado_em",
    )
    list_filter = ("acao", "perfil_solicitado", "status")
    search_fields = ("solicitante__username", "alvo__username", "justificativa")
    readonly_fields = (
        "solicitante",
        "alvo",
        "acao",
        "perfil_solicitado",
        "prazo_dias",
        "justificativa",
        "status",
        "executor",
        "executado_em",
        "criado_em",
        "atualizado_em",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(LogAuditoria)
class LogAuditoriaAdmin(admin.ModelAdmin):
    list_display = ("criado_em", "evento", "entidade", "entidade_id", "usuario")
    list_filter = ("evento", "entidade")
    search_fields = ("evento", "entidade")
    date_hierarchy = "criado_em"
    readonly_fields = (
        "usuario",
        "evento",
        "entidade",
        "entidade_id",
        "detalhe",
        "criado_em",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
