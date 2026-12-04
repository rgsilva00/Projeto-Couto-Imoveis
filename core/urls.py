from django.urls import path

from core import views
from core.views import pwa as pwa_views

urlpatterns = [
    path("health/", views.health, name="health"),
    path("manifest.webmanifest", pwa_views.manifest, name="manifest"),
    path("sw.js", pwa_views.service_worker, name="service_worker"),
    path("offline/", pwa_views.offline, name="offline"),
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("painel/", views.painel, name="painel"),
    path("cadastros/", views.cadastros, name="cadastros"),
    path("cadastros/arquivar/", views.cadastro_arquivar, name="cadastro_arquivar"),
    path("contratos/novo/", views.contrato_novo, name="contrato_novo"),
    path(
        "contratos/<int:pk>/resultado/",
        views.contrato_resultado,
        name="contrato_resultado",
    ),
    path("contratos/<int:pk>/pdf/", views.contrato_pdf, name="contrato_pdf"),
    path(
        "contratos/<int:pk>/nova-versao/",
        views.contrato_nova_versao,
        name="contrato_nova_versao",
    ),
    path("consultas/", views.consultas, name="consultas"),
    path("usuarios/", views.usuarios, name="usuarios"),
    path("meus-contratos/", views.area_inquilino, name="area_inquilino"),
    path("administracao/", views.administracao, name="administracao"),
    path("documentacao/", views.documentacao, name="documentacao"),
    path(
        "administracao/solicitacoes/executar/",
        views.solicitacao_executar,
        name="solicitacao_executar",
    ),
    path(
        "administracao/solicitacoes/recusar/",
        views.solicitacao_recusar,
        name="solicitacao_recusar",
    ),
]
