# Couto Imóveis

Sistema de gestão de contratos de locação da Couto Imóveis: cadastro de partes e
imóveis, geração de contrato imutável em PDF (CU-01) e concessão/revogação de
acesso por solicitação (CU-02). Django 5.2 + PostgreSQL 16, interface em
AdminLTE/Bootstrap vendorizados.

## Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.13 (gerenciado por `uv`) |
| Framework | Django 5.2 LTS |
| Banco | PostgreSQL 16 (container Docker no desenvolvimento; Render Postgres na produção) |
| PDF | ReportLab (via entregue) e python-docx (modelo interno) |
| Interface | AdminLTE 4 + Bootstrap 5.3 + Bootstrap Icons (sem CDN) |
| Testes | `django.test` — 247 testes |

## Como rodar (desenvolvimento)

Pré-requisitos: `uv` (para rodar fora do container) e Docker Desktop em execução.

### Opção A — tudo em container (recomendado)

```bash
docker compose up -d --build
# aplicação em http://127.0.0.1:8000
```

O `docker-compose.yml` sobe **web** (`Dockerfile.dev`, Django com autoreload) e
**db** (PostgreSQL 16), reaproveitando o volume `couto_pgdata` — os dados
sobrevivem a `docker compose down`. Migrações e seed:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py seed_dev
```

### Opção B — banco em container, aplicação na máquina

```bash
docker compose up -d db        # só o PostgreSQL, em 127.0.0.1:5432

uv sync
uv run python manage.py migrate
uv run python manage.py seed_dev
uv run python manage.py runserver 127.0.0.1:8010
```

- Aplicação: <http://127.0.0.1:8010/> (opção B) ou <http://127.0.0.1:8000/> (opção A)
- Login do produto: `/login/` · Django Admin: `/admin/`

Para recriar o banco do zero, apague o volume **conscientemente**:

```bash
docker compose down          # mantém os dados
docker compose down -v       # apaga o volume couto_pgdata
```

O `.env` (não versionado) traz `POSTGRES_*`, `SECRET_KEY` e `DEBUG=True`; o
`.env.example` documenta cada variável. `DATABASE_URL`, quando presente, tem
precedência sobre as `POSTGRES_*`. Dentro do compose, o `web` recebe
`POSTGRES_HOST=db` por cima do `.env`.

## Acessos de desenvolvimento

Contas criadas por `uv run python manage.py seed_dev`. São **fictícias e
exclusivas do ambiente local** — não existem em produção.

| Perfil | Login | E-mail | Senha | Tela inicial |
|---|---|---|---|---|
| Gestor | `rogerio.silva` | `rogerio.silva@couto.demo` | `couto-demo-2026` | `/painel/` |
| Operacional | `ana.souza` | `ana.souza@couto.demo` | `couto-demo-2026` | `/painel/` |
| Suporte Técnico | `carlos.mendes` | `carlos.mendes@couto.demo` | `couto-demo-2026` | `/administracao/` |
| Inquilino | `maria.silva` | `maria.silva@couto.demo` | `couto-demo-2026` | `/meus-contratos/` |
| **Django Admin** | `admin` | `admin@demo.couto` | `admin-demo-2026` | `/admin/` |

Observações:

- O **login do produto aceita e-mail ou usuário** (`rogerio.silva` ou
  `rogerio.silva@couto.demo`); o **Django Admin** também aceita os dois.
- A senha `couto-demo-2026` é **somente do ambiente local**; em produção não
  há contas de demonstração.
- A senha do admin pode ser trocada na criação do seed com a variável
  `DEMO_ADMIN_PASSWORD`.
- A conta `ana.lima@demo.couto` (perfil Inquilino) nasce do fluxo do CU-02, ao
  executar a solicitação de concessão; por isso não está no seed.
- O seed é idempotente: rodar de novo não duplica dados nem reativa contas
  revogadas.
- Trocar uma senha: `uv run python manage.py changepassword <usuario>`.

## Testes

```bash
uv run python manage.py test            # suíte completa (247 testes)
uv run python manage.py check           # verificação do projeto
uv run python manage.py check --deploy  # avisos de produção (resolvidos em prod.py)
```

## Estrutura

```
couto_imoveis/     settings (base/dev/prod), urls e wsgi
core/              models, services, selectors, forms, views, admin, tests
views/             templates (layouts/, partials/, pages/)
static/            CSS, JS, imagens e vendor (AdminLTE/Bootstrap)
docs/              documento de requisitos versionado (servido em /documentacao/)
scripts/           ensaio de produção local
```

## PWA e responsividade

O sistema é instalável como aplicativo (PWA) e funciona em celular:

- `manifest.webmanifest` com ícones 192/512 e maskable, `display: standalone` e tema `#162230`;
- service worker em `/sw.js` (escopo `/`) que guarda **apenas** estáticos e a página
  `/offline/` — HTML autenticado e PDFs nunca entram no cache;
- página `/offline/` e registro automático do service worker em `static/js/couto.js`;
- layout verificado a 390×844 (iPhone) em login, painel, cadastros, novo contrato,
  consultas, usuários, administração e documentação, sem estouro horizontal.

## Documentação

O documento consolidado vive no repositório em
`docs/documento-requisitos-couto.md` e é servido dentro do sistema em
**/documentacao/** (perfil Suporte Técnico, via Administração → Documentação).
O mesmo arquivo é a fonte do PDF/`.docx` entregue à disciplina.

## Produção

No Render não existem contas de demonstração: o superusuário é criado uma vez
com `uv run python manage.py createsuperuser` (ver §10.10 do documento de
requisitos) e as senhas vivem nas variáveis de ambiente do serviço.

A configuração de produção é `couto_imoveis/settings/prod.py`, carregada com
`DJANGO_SETTINGS_MODULE=couto_imoveis.settings.prod`:

| Variável | Obrigatória | Observação |
|---|---|---|
| `SECRET_KEY` | sim | 50+ caracteres aleatórios (`secrets.token_urlsafe(50)`) |
| `DATABASE_URL` | sim | Render Postgres; a `prod.py` força `sslmode=require` |
| `ALLOWED_HOSTS` | sim | `couto-imoveis.onrender.com`; `RENDER_EXTERNAL_HOSTNAME` entra sozinho |
| `CSRF_TRUSTED_ORIGINS` | opcional | o domínio do Render entra sozinho |
| `DEBUG` | — | sempre `False` na `prod.py` |

O `build.sh` executa exatamente este build no Render:

```bash
uv sync --frozen --no-dev
uv run python manage.py collectstatic --noinput --clear
```

Start:

```bash
uv run gunicorn couto_imoveis.wsgi:application --bind 0.0.0.0:$PORT
```

Os estáticos são servidos pelo WhiteNoise a partir de `staticfiles/` (o
`collectstatic` gera o manifesto com hash).

### Ensaio de produção local (P4)

Antes de tocar no Render, o sistema roda com `settings.prod` + gunicorn em um
container, contra o mesmo banco do desenvolvimento:

```bash
docker compose --profile ensaio up -d --build ensaio
uv run python scripts/ensaio_prod.py
docker compose --profile ensaio stop ensaio
docker compose --profile ensaio rm -f ensaio
```

O `scripts/ensaio_prod.py` verifica redirecionamento HTTPS, HSTS e demais
cabeçalhos, estáticos com hash servidos pelo WhiteNoise, login real do Gestor,
Admin, PDF inline/attachment e 404 sem vazamento de `DEBUG`. Sai com código 1
se algo falhar.

## Deploy no Render

**Produção:** https://couto-imoveis-5p8j.onrender.com (plano free, região Oregon).
Blueprint `Couto Imoveis` no workspace `Projeto-Couto-Imoveis`, com auto-sync na branch `main`.

O `render.yaml` é o blueprint: cria o **Web Service** Python e o **PostgreSQL**
gerenciado, com build, migração de pré-deploy e health check já configurados.

1. Enviar o repositório para o GitHub (`git push`).
2. No Render: **New → Blueprint** e selecionar o repositório.
3. O blueprint define:
   - `buildCommand: bash build.sh` — instala o `uv`, `uv sync --frozen --no-dev` e `collectstatic`;
   - `startCommand` roda `migrate` e `garantir_superusuario` (idempotentes) e sobe o gunicorn — no plano free o Render não aceita `preDeployCommand`;
   - `healthCheckPath: /health/`;
   - `SECRET_KEY` gerada e `DATABASE_URL` vinda do banco.
4. No start, `migrate` e `garantir_superusuario` rodam antes do gunicorn. Para o comando
   criar o admin, defina `ADMIN_EMAIL` e `ADMIN_PASSWORD` nas variáveis do
   serviço antes do primeiro deploy; sem elas ele não cria nada e o
   superusuário pode ser criado pelo **Shell** com `createsuperuser`.
5. Conferir `/health/` e entrar em `/admin/`.

`ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` saem de `RENDER_EXTERNAL_HOSTNAME`;
domínio próprio exige cadastrar as duas variáveis.

O Postgres gratuito do Render expira em **30 dias** — o calendário de backup
está em §11.7.2 do documento de requisitos.
