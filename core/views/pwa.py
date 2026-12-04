"""PWA: manifest, service worker e página offline.

O service worker fica na raiz (``/sw.js``) para controlar todo o escopo. Ele
cacheia **apenas** estáticos e a página offline — nunca HTML autenticado nem
PDFs (que já saem com ``Cache-Control: no-store``).
"""

from __future__ import annotations

from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static

VERSAO_SW = "2026-12-04.1"


def manifest(request: HttpRequest) -> HttpResponse:
    dados = {
        "name": "Couto Imóveis — Gestão de Contratos",
        "short_name": "Couto",
        "description": "Contratos, cadastros e acessos da Couto Imóveis.",
        "lang": "pt-BR",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "background_color": "#FFFFFF",
        "theme_color": "#162230",
        "icons": [
            {
                "src": static("img/icons/icon-192.png"),
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": static("img/icons/icon-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any",
            },
            {
                "src": static("img/icons/maskable-512.png"),
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "maskable",
            },
        ],
        "shortcuts": [
            {"name": "Painel", "url": "/painel/"},
            {"name": "Consultas", "url": "/consultas/"},
        ],
    }
    resposta = JsonResponse(dados, json_dumps_params={"ensure_ascii": False})
    resposta["Content-Type"] = "application/manifest+json"
    return resposta


def service_worker(request: HttpRequest) -> HttpResponse:
    resposta = render(
        request,
        "pwa/sw.js",
        {"versao": VERSAO_SW},
        content_type="application/javascript",
    )
    resposta["Service-Worker-Allowed"] = "/"
    resposta["Cache-Control"] = "no-cache"
    return resposta


def offline(request: HttpRequest) -> HttpResponse:
    return render(request, "pages/offline.html", {"page_title": "Sem conexão"})
