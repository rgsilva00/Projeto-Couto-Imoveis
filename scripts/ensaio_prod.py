"""Ensaio de produção local (P4) — gunicorn + ``settings.prod`` + WhiteNoise.

Simula o Render na máquina: o proxy termina o TLS e encaminha
``X-Forwarded-Proto: https``. Como o gunicorn local fala HTTP, o script:

* envia o cabeçalho ``X-Forwarded-Proto`` em todas as requisições;
* envia ``Referer`` no POST de login (o Django exige em requisição segura);
* guarda e reenvia os cookies manualmente, porque ``Secure`` impediria o
  cliente HTTP de devolvê-los por HTTP.

Uso (com o gunicorn de produção já no ar em 127.0.0.1:8020)::

    uv run python scripts/ensaio_prod.py
    BASE_URL=http://127.0.0.1:8020 uv run python scripts/ensaio_prod.py

Sai com código 1 se algum check falhar. Não altera dados: só lê o contrato 8
do seed (gere o seed antes) e faz um login real do Gestor.
"""

from __future__ import annotations

import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8020").rstrip("/")
HOST = urllib.parse.urlsplit(BASE).netloc
HTTPS = {"X-Forwarded-Proto": "https"}
cookies: dict[str, str] = {}
falhas: list[str] = []


class SemRedirecionar(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


SEM_REDIRECT = urllib.request.build_opener(SemRedirecionar)


def checar(nome: str, ok: bool, detalhe: str = "") -> None:
    marca = "  OK  " if ok else " FALHA"
    print(f"{marca}  {nome}" + (f" — {detalhe}" if detalhe else ""))
    if not ok:
        falhas.append(nome)


def cookie_header() -> dict[str, str]:
    if not cookies:
        return {}
    return {"Cookie": "; ".join(f"{k}={v}" for k, v in cookies.items())}


def absorver(resp) -> None:
    for bruto in resp.headers.get_all("Set-Cookie") or []:
        par = bruto.split(";", 1)[0]
        if "=" in par:
            nome, valor = par.split("=", 1)
            if valor in ("", '""'):
                cookies.pop(nome, None)
            else:
                cookies[nome] = valor


def abrir(
    caminho: str,
    *,
    dados: dict[str, str] | None = None,
    https: bool = True,
    extra: dict[str, str] | None = None,
    seguir: bool = True,
):
    headers = {"User-Agent": "ensaio-prod"}
    if https:
        headers.update(HTTPS)
    headers.update(cookie_header())
    if extra:
        headers.update(extra)
    corpo = urllib.parse.urlencode(dados).encode() if dados is not None else None
    req = urllib.request.Request(BASE + caminho, data=corpo, headers=headers)
    abridor = urllib.request.urlopen if seguir else SEM_REDIRECT.open
    try:
        resp = abridor(req, timeout=30)
        absorver(resp)
        return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as exc:
        absorver(exc)
        return exc.code, exc.headers, exc.read()


def main() -> int:
    print(f"Ensaio de produção em {BASE}\n")

    print("== Cabeçalhos e redirecionamento ==")
    status, headers, _ = abrir("/health/", https=False, seguir=False)
    checar(
        "HTTP sem proxy responde 301 para https",
        status == 301 and headers.get("Location", "").startswith("https://"),
        f"{status} {headers.get('Location')}",
    )

    status, headers, corpo = abrir("/health/")
    checar("GET /health/ = 200", status == 200, str(status))
    checar(
        "health é JSON",
        headers.get("Content-Type", "").startswith("application/json"),
        headers.get("Content-Type", ""),
    )
    checar("corpo do health = ok", b'"ok"' in corpo, corpo[:60].decode(errors="replace"))

    print("== Cabeçalhos de segurança ==")
    hsts = headers.get("Strict-Transport-Security", "")
    checar(
        "HSTS com 1 ano, subdomínios e preload",
        "max-age=31536000" in hsts and "includeSubDomains" in hsts and "preload" in hsts,
        hsts,
    )
    checar(
        "X-Content-Type-Options: nosniff",
        headers.get("X-Content-Type-Options") == "nosniff",
        str(headers.get("X-Content-Type-Options")),
    )
    checar(
        "X-Frame-Options: DENY",
        headers.get("X-Frame-Options") == "DENY",
        str(headers.get("X-Frame-Options")),
    )
    checar(
        "Referrer-Policy",
        headers.get("Referrer-Policy") == "same-origin",
        str(headers.get("Referrer-Policy")),
    )

    print("== Login e estáticos ==")
    status, headers, corpo = abrir("/login/")
    checar("GET /login/ = 200", status == 200, str(status))
    html = corpo.decode(errors="replace")
    checar("campo 'E-mail ou usuário' presente", "E-mail ou usu" in html)
    checar("cookie de CSRF emitido", "csrftoken" in cookies, ", ".join(cookies))

    casados = re.findall(r'(?:href|src)="(/static/[^"]+)"', html)
    css = [c for c in casados if c.endswith(".css")]
    js = [c for c in casados if c.endswith(".js")]
    checar(
        "CSS com hash no nome (manifest)",
        any(re.search(r"\.[0-9a-f]{12}\.css$", c) for c in css),
        str(css[:2]),
    )
    checar(
        "JS com hash no nome (manifest)",
        any(re.search(r"\.[0-9a-f]{12}\.js$", c) for c in js),
        str(js[:2]),
    )
    if css:
        status, headers, corpo_css = abrir(css[0], extra={"Accept-Encoding": "gzip"})
        checar(
            "CSS servido pelo WhiteNoise = 200",
            status == 200 and len(corpo_css) > 1000,
            f"{css[0]} ({len(corpo_css)} bytes)",
        )
        cache = headers.get("Cache-Control", "")
        checar(
            "cache longo e imutável no CSS",
            "immutable" in cache and "max-age=3153" in cache,
            cache,
        )
        checar(
            "CSS comprimido (gzip/br)",
            headers.get("Content-Encoding") in ("gzip", "br"),
            str(headers.get("Content-Encoding")),
        )
    status, _, _ = abrir("/static/nao-existe.css")
    checar("estático inexistente = 404", status == 404, str(status))

    token = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', html)
    checar("token CSRF no formulário", token is not None)

    print("== Sessão real do Gestor ==")
    if token:
        dados = {
            "csrfmiddlewaretoken": token.group(1),
            "email": "rogerio.silva@couto.demo",
            "senha": "couto-demo-2026",
        }
        status, headers, _ = abrir(
            "/login/",
            dados=dados,
            extra={"Referer": f"https://{HOST}/login/"},
            seguir=False,
        )
        checar(
            "POST /login/ redireciona",
            status in (301, 302, 303),
            f"{status} {headers.get('Location')}",
        )
        checar("sessionid emitido", "sessionid" in cookies)
        status, headers, corpo = abrir(headers.get("Location", "/painel/"))
        checar("Painel autenticado = 200", status == 200, str(status))
        checar("Painel mostra o usuário", "Gestor" in corpo.decode(errors="replace"))

        status, _, _ = abrir("/admin/login/")
        checar("Admin do Django = 200", status == 200, str(status))

        status, headers, corpo = abrir("/contratos/8/pdf/")
        checar("PDF do contrato = 200", status == 200, str(status))
        checar(
            "PDF é application/pdf",
            headers.get("Content-Type") == "application/pdf",
            str(headers.get("Content-Type")),
        )
        checar("PDF começa com %PDF", corpo[:4] == b"%PDF", corpo[:8].decode(errors="replace"))
        checar(
            "PDF inline por padrão",
            "inline" in headers.get("Content-Disposition", ""),
            str(headers.get("Content-Disposition")),
        )
        status, headers, _ = abrir("/contratos/8/pdf/?baixar=1")
        checar(
            "PDF para download",
            "attachment" in headers.get("Content-Disposition", ""),
            str(headers.get("Content-Disposition")),
        )

        status, _, _ = abrir("/contratos/999999/pdf/")
        checar("PDF inexistente = 404", status == 404, str(status))

        status, _, corpo = abrir("/nao-existe/")
        checar("página inexistente = 404", status == 404, str(status))
        checar(
            "404 não vaza DEBUG",
            b"DisallowedHost" not in corpo and b"Traceback" not in corpo,
        )

    print()
    if falhas:
        print(f"FALHAS ({len(falhas)}): {', '.join(falhas)}")
        return 1
    print("Todos os checks passaram.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
