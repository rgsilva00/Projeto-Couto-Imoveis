"""Views das telas.

A partir da Etapa 3 a autenticação é real: o perfil vem de
``request.user`` (Django Auth) e cada view declara quem pode entrar. O
``?perfil=`` da Etapa 1 deixou de existir. Os cadastros persistem desde a
Etapa 4 e o Novo Contrato gera a via imutável desde a Etapa 6.
"""

from __future__ import annotations

from functools import lru_cache

import markdown as markdown_lib

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.core.exceptions import ValidationError
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from core import selectors
from core.auditoria import Evento, contexto_da_requisicao, registrar_evento
from core.forms import SolicitacaoAcessoForm
from core.models import Contrato, Imovel, Inquilino, Locador, SolicitacaoAcesso
from core.navigation import (
    PERFIL_GESTOR,
    PERFIL_INQUILINO,
    PERFIL_OPERACIONAL,
    PERFIL_SUPORTE,
    PERFIS,
    primeiro_destino,
)
from core.permissions import perfil_requerido
from core.services import acesso as servico_acesso
from core.services import cadastros as servico_cadastros
from core.services import geracao as servico_geracao

Usuario = get_user_model()

ETAPAS_CONTRATO = [
    {"numero": 1, "rotulo": "Imóvel"},
    {"numero": 2, "rotulo": "Locadores"},
    {"numero": 3, "rotulo": "Inquilinos"},
    {"numero": 4, "rotulo": "Vigência"},
]

ABAS_ADMIN = {
    "logs": "Logs",
    "configuracao": "Configuração",
    "documentacao": "Documentação",
    "usuarios": "Usuários",
}

# Documento de requisitos versionado junto com o código (docs/) e servido
# na Administração Técnica — o mesmo texto no Git e no Render.
DOCUMENTO_REQUISITOS = settings.BASE_DIR / "docs" / "documento-requisitos-couto.md"

GESTAO = (PERFIL_GESTOR, PERFIL_OPERACIONAL)


def _contexto(page_title: str, ativo: str, **extra) -> dict:
    contexto = {"page_title": page_title, "ativo": ativo}
    contexto.update(extra)
    return contexto


def _destino_seguro(request: HttpRequest, next_url: str | None, padrao: str) -> str:
    if next_url and url_has_allowed_host_and_scheme(
        next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return reverse(padrao)


def _usuario_por_identificador(identificador: str):
    """Resolve o campo de login: e-mail (preferencial) ou usuário (§7.4.2)."""
    if not identificador:
        return None
    return (
        Usuario.objects.filter(email__iexact=identificador).first()
        or Usuario.objects.filter(username__iexact=identificador).first()
    )


def health(request: HttpRequest) -> JsonResponse:
    """Health check do Render (§11.3.3)."""
    return JsonResponse(
        {"status": "ok", "servico": "couto-imoveis", "versao": "0.1.0"}
    )


def home(request: HttpRequest) -> HttpResponse:
    if not request.user.is_authenticated:
        return redirect("login")
    return redirect(primeiro_destino(request.user.perfil))


def login_view(request: HttpRequest) -> HttpResponse:
    next_url = request.POST.get("next") or request.GET.get("next") or ""

    if request.user.is_authenticated:
        return redirect(_destino_seguro(request, next_url, primeiro_destino(request.user.perfil)))

    contexto = {
        "page_title": "Acesso",
        "erro": False,
        "conta_revogada": False,
        "next": next_url,
    }

    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        senha = request.POST.get("senha", "")
        contexto["email"] = email

        alvo = _usuario_por_identificador(email)

        if (
            alvo is not None
            and alvo.acesso_expira_em
            and alvo.acesso_expira_em <= timezone.now()
        ):
            # RN09: o prazo do Operacional venceu — desliga a conta e avisa.
            servico_acesso.expirar_acessos_vencidos()
            contexto["conta_expirada"] = True
            return render(request, "pages/login.html", contexto)

        if alvo is not None and not alvo.is_active:
            registrar_evento(
                evento=Evento.LOGIN_REVOGADO,
                entidade="Usuario",
                entidade_id=alvo.pk,
                detalhe={"email": email, **contexto_da_requisicao(request)},
            )
            contexto["conta_revogada"] = True
            return render(request, "pages/login.html", contexto)

        usuario = authenticate(request, username=email, password=senha)
        if usuario is None:
            registrar_evento(
                evento=Evento.LOGIN_FALHA,
                entidade="Usuario",
                entidade_id=alvo.pk if alvo else 0,
                detalhe={"email": email, **contexto_da_requisicao(request)},
            )
            contexto["erro"] = True
            return render(request, "pages/login.html", contexto)

        login(request, usuario)
        request.session.set_expiry(settings.SESSION_COOKIE_AGE)
        registrar_evento(
            usuario=usuario,
            evento=Evento.LOGIN_SUCESSO,
            entidade="Usuario",
            entidade_id=usuario.pk,
            detalhe={"perfil": usuario.perfil, **contexto_da_requisicao(request)},
        )
        return redirect(
            _destino_seguro(request, next_url, primeiro_destino(usuario.perfil))
        )

    contexto["erro"] = request.GET.get("erro") == "1"
    contexto["conta_revogada"] = request.GET.get("conta") == "revogada"
    return render(request, "pages/login.html", contexto)


@perfil_requerido(*PERFIS)
@require_POST
def logout_view(request: HttpRequest) -> HttpResponse:
    registrar_evento(
        usuario=request.user,
        evento=Evento.LOGOUT,
        entidade="Usuario",
        entidade_id=request.user.pk,
        detalhe={"perfil": request.user.perfil, **contexto_da_requisicao(request)},
    )
    logout(request)
    messages.info(request, "Sessão encerrada.")
    return redirect("login")


@perfil_requerido(PERFIL_GESTOR, PERFIL_OPERACIONAL, PERFIL_SUPORTE)
def painel(request: HttpRequest) -> HttpResponse:
    contexto = _contexto(
        "Painel",
        "painel",
        resumo=selectors.resumo(request.user),
        contratos=selectors.contratos_recentes(request.user),
    )
    return render(request, "pages/painel.html", contexto)


@perfil_requerido(*GESTAO)
def cadastros(request: HttpRequest) -> HttpResponse:
    tipo = request.GET.get("tipo", servico_cadastros.CHAVE_PADRAO)
    if tipo not in servico_cadastros.TIPOS:
        tipo = servico_cadastros.CHAVE_PADRAO
    config = servico_cadastros.configuracao(tipo)

    registro = None
    editar = request.GET.get("editar", "").strip()
    if editar:
        registro = get_object_or_404(config["model"], pk=editar)

    if request.method == "POST":
        form = config["form"](request.POST, instance=registro)
        if form.is_valid():
            _, criado = servico_cadastros.salvar(form, tipo, request.user)
            acao = "cadastrado" if criado else "atualizado"
            messages.success(
                request, f"{config['singular']} {acao} com sucesso."
            )
            marcador = "salvo" if criado else "editado"
            return redirect(
                f"{reverse('cadastros')}?tipo={tipo}&{marcador}=1"
            )
    else:
        form = config["form"](instance=registro, autofocus=registro is None)

    existente = None
    if form.errors and config["documento"]:
        existente = servico_cadastros.buscar_documento(
            tipo, form.data.get(config["documento"])
        )

    campo_documento = config["documento"]
    campos = []
    erros_por_campo = form.errors.as_data()
    for nome, coluna in config["campos"]:
        campo = form[nome]
        erros = list(campo.errors)
        codigos = {erro.code for erro in erros_por_campo.get(nome, [])}
        if erros:
            attrs = campo.field.widget.attrs
            classes = attrs.get("class", "")
            if "is-invalid" not in classes:
                attrs["class"] = f"{classes} is-invalid".strip()
            attrs["aria-invalid"] = "true"
            attrs["aria-describedby"] = f"erro-{nome}"
        campos.append(
            {
                "nome": nome,
                "rotulo": campo.label,
                "obrigatorio": campo.field.required,
                "bound": campo,
                "col": coluna,
                "erros": erros,
                "duplicado": nome == campo_documento and "unique" in codigos,
            }
        )

    termo = request.GET.get("q", "").strip()
    linhas = servico_cadastros.linhas(tipo, termo)

    abas = [
        {
            "tipo": chave,
            "rotulo": cfg["plural"],
            "total": cfg["model"].objects.count(),
        }
        for chave, cfg in servico_cadastros.TIPOS.items()
    ]

    contexto = _contexto(
        f"Cadastros · {config['singular']}",
        "cadastros",
        tipo=tipo,
        config=config,
        form=form,
        campos=campos,
        editando=registro is not None,
        registro=registro,
        existente=existente,
        abas=abas,
        linhas=linhas,
        colunas=config["colunas"],
        total=len(linhas),
        termo=termo,
    )
    return render(request, "pages/cadastros.html", contexto)


@perfil_requerido(*GESTAO)
@require_POST
def cadastro_arquivar(request: HttpRequest) -> HttpResponse:
    tipo = request.POST.get("tipo", servico_cadastros.CHAVE_PADRAO)
    if tipo not in servico_cadastros.TIPOS:
        tipo = servico_cadastros.CHAVE_PADRAO
    config = servico_cadastros.configuracao(tipo)

    registro = get_object_or_404(config["model"], pk=request.POST.get("pk"))
    nome = str(registro)
    servico_cadastros.arquivar(registro, tipo, request.user)
    messages.success(
        request,
        f"Cadastro arquivado: {nome}. O histórico foi preservado (exclusão lógica).",
    )
    return redirect(f"{reverse('cadastros')}?tipo={tipo}&arquivado=1")


@perfil_requerido(*GESTAO)
def contrato_novo(request: HttpRequest) -> HttpResponse:
    """Assistente de 4 etapas; nada é gravado antes de ``Gerar contrato``."""
    rascunho = servico_geracao.RascunhoContrato(request.session)
    erro_geral = ""
    erros: dict[str, str] = {}

    if request.method == "POST":
        acao = request.POST.get("acao", "")

        if acao == "cancelar":
            rascunho.limpar()
            messages.info(request, "Novo contrato cancelado; nada foi gravado.")
            return redirect("painel")

        if acao == "selecionar_imovel":
            erro_geral = rascunho.definir_imovel(request.POST.get("imovel")) or ""
            if not erro_geral:
                rascunho.avancar()
                return redirect(f"{reverse('contrato_novo')}?etapa=2")

        elif acao in {"adicionar_locador", "adicionar_inquilino"}:
            tipo = acao.removeprefix("adicionar_")
            erro_geral = rascunho.adicionar(tipo, request.POST.get("pessoa")) or ""
            if not erro_geral:
                return redirect(f"{reverse('contrato_novo')}?etapa={rascunho.etapa}")

        elif acao.startswith("remover_"):
            tipo, _, pk = acao.partition(":")
            rascunho.remover(tipo.removeprefix("remover_"), pk)
            return redirect(f"{reverse('contrato_novo')}?etapa={rascunho.etapa}")

        elif acao == "voltar":
            rascunho.voltar()
            return redirect(f"{reverse('contrato_novo')}?etapa={rascunho.etapa}")

        elif acao == "avancar":
            if rascunho.pronto_para(rascunho.etapa):
                rascunho.avancar()
                return redirect(f"{reverse('contrato_novo')}?etapa={rascunho.etapa}")
            erro_geral = "Complete esta etapa antes de avançar."

        elif acao == "gerar":
            erros = rascunho.definir_vigencia(
                request.POST.get("inicio", ""),
                request.POST.get("fim", ""),
                request.POST.get("valor", ""),
            )
            if not erros:
                try:
                    contrato, documento = servico_geracao.GeracaoContratoService().gerar(
                        usuario=request.user,
                        imovel=rascunho.imovel(),
                        locadores=rascunho.locadores(),
                        inquilinos=rascunho.inquilinos(),
                        inicio=rascunho.inicio,
                        fim=rascunho.fim,
                        valor=rascunho.valor,
                    )
                except ValidationError as exc:
                    erro_geral = " ".join(exc.messages)
                else:
                    rascunho.limpar()
                    messages.success(
                        request,
                        f"Contrato {contrato.numero} gerado (versão {documento.versao}).",
                    )
                    return redirect("contrato_resultado", pk=contrato.pk)

    etapa_pedida = request.GET.get("etapa")
    if etapa_pedida is not None:
        rascunho.ir_para(etapa_pedida)

    locadores = rascunho.locadores()
    inquilinos = rascunho.inquilinos()
    ids_locadores = [locador.pk for locador in locadores]
    ids_inquilinos = [inquilino.pk for inquilino in inquilinos]

    contexto = _contexto(
        "Novo Contrato",
        "contrato_novo",
        etapa=rascunho.etapa,
        etapas=rascunho.etapas(),
        resumo=rascunho.resumo(),
        imovel_selecionado=rascunho.imovel(),
        imoveis=Imovel.objects.order_by("endereco"),
        locadores=locadores,
        inquilinos=inquilinos,
        locadores_disponiveis=Locador.objects.exclude(pk__in=ids_locadores),
        inquilinos_disponiveis=Inquilino.objects.exclude(pk__in=ids_inquilinos),
        inicio=(
            servico_geracao.data_br(rascunho.inicio) if rascunho.inicio else ""
        ),
        fim=servico_geracao.data_br(rascunho.fim) if rascunho.fim else "",
        valor=(
            f"{rascunho.valor:.2f}".replace(".", ",")
            if rascunho.valor is not None
            else ""
        ),
        erros=erros,
        erro_geral=erro_geral,
        pode_avancar=rascunho.pronto_para(rascunho.etapa),
        pode_gerar=rascunho.tem_estrutura,
    )
    return render(request, "pages/contrato_novo.html", contexto)


@perfil_requerido(*GESTAO)
def contrato_resultado(request: HttpRequest, pk: int) -> HttpResponse:
    contrato = get_object_or_404(
        Contrato.objects.para_usuario(request.user), pk=pk
    )
    documento = contrato.documentos.first()
    if documento is None:
        raise Http404("Contrato sem documento gerado.")

    contexto = _contexto(
        "Contrato gerado",
        "contrato_novo",
        contrato={
            "pk": contrato.pk,
            "numero": contrato.numero,
            "versao": contrato.versao_atual,
            "arquivo": documento.nome_arquivo,
            "hash": documento.hash_sha256,
            "hash_curto": documento.hash_sha256[:16],
            "gerado_em": selectors.data_hora(documento.gerado_em),
            "tamanho": f"{documento.tamanho_bytes / 1024:.1f} KB",
            "integridade": documento.verificar_integridade(),
        },
    )
    return render(request, "pages/contrato_resultado.html", contexto)


@perfil_requerido(PERFIL_GESTOR, PERFIL_OPERACIONAL, PERFIL_INQUILINO)
def contrato_pdf(request: HttpRequest, pk: int) -> HttpResponse:
    """Entrega a via em PDF: ``inline`` para ler, ``?baixar=1`` para baixar."""
    contrato = get_object_or_404(
        Contrato.objects.para_usuario(request.user), pk=pk
    )
    documentos = contrato.documentos.all()
    versao = request.GET.get("versao")
    if versao:
        documentos = documentos.filter(versao=versao)
    documento = documentos.first()
    if documento is None:
        raise Http404("Documento não encontrado para este contrato.")

    if not documento.verificar_integridade():
        registrar_evento(
            usuario=request.user,
            evento=Evento.DOCUMENTO_INTEGRIDADE_FALHA,
            entidade="DocumentoGerado",
            entidade_id=documento.pk,
            detalhe={
                "contrato": contrato.numero,
                "versao": documento.versao,
                **contexto_da_requisicao(request),
            },
        )
        return HttpResponse(
            "Falha de integridade: o documento não corresponde ao hash registrado.",
            status=409,
            content_type="text/plain; charset=utf-8",
        )

    baixar = request.GET.get("baixar") == "1"
    resposta = HttpResponse(bytes(documento.conteudo), content_type="application/pdf")
    resposta["Content-Disposition"] = (
        f'{"attachment" if baixar else "inline"}; '
        f'filename="{documento.nome_arquivo}"'
    )
    resposta["X-Content-Type-Options"] = "nosniff"
    resposta["Cache-Control"] = "private, no-store"
    registrar_evento(
        usuario=request.user,
        evento=Evento.DOCUMENTO_ACESSADO,
        entidade="DocumentoGerado",
        entidade_id=documento.pk,
        detalhe={
            "contrato": contrato.numero,
            "versao": documento.versao,
            "acao": "download" if baixar else "visualizar",
            **contexto_da_requisicao(request),
        },
    )
    return resposta


@perfil_requerido(*GESTAO)
@require_POST
def contrato_nova_versao(request: HttpRequest, pk: int) -> HttpResponse:
    """Correção pós-geração: emite ``vN+1`` e preserva a anterior (RN01)."""
    contrato = get_object_or_404(
        Contrato.objects.para_usuario(request.user), pk=pk
    )
    documento = servico_geracao.GeracaoContratoService().nova_versao(
        contrato, request.user
    )
    messages.success(
        request,
        f"Nova versão gerada: {contrato.numero} · v{documento.versao}.",
    )
    return redirect("contrato_resultado", pk=contrato.pk)


@perfil_requerido(*GESTAO)
def consultas(request: HttpRequest) -> HttpResponse:
    termo = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    periodo = request.GET.get("periodo", "")
    if status not in {"", "vigente", "a_vencer", "vencido"}:
        status = ""
    if periodo not in {"", "2025", "2026", "2027"}:
        periodo = ""

    resultados = selectors.listar_contratos(
        request.user, termo=termo, status=status, periodo=periodo
    )

    numero = request.GET.get("contrato")
    detalhe = selectors.buscar_contrato(request.user, numero)
    aba = request.GET.get("aba", "detalhe")

    contexto = _contexto(
        "Consultas",
        "consultas",
        contratos=resultados,
        total=len(resultados),
        termo=termo,
        status=status,
        periodo=periodo,
        detalhe=detalhe,
        aba=aba if detalhe else "detalhe",
        historico=selectors.historico_do_contrato(detalhe) if detalhe else [],
    )
    return render(request, "pages/consultas.html", contexto)


@perfil_requerido(PERFIL_INQUILINO)
def area_inquilino(request: HttpRequest) -> HttpResponse:
    contexto = _contexto(
        "Meus Contratos",
        "inquilino",
        contratos=selectors.contratos_do_inquilino(request.user),
    )
    return render(request, "pages/area_inquilino.html", contexto)


@perfil_requerido(PERFIL_SUPORTE)
def administracao(request: HttpRequest) -> HttpResponse:
    aba = request.GET.get("aba", "usuarios")
    if aba not in ABAS_ADMIN:
        aba = "usuarios"

    servico_acesso.expirar_solicitacoes_vencidas()

    contexto = _contexto(
        "Administração Técnica",
        "administracao",
        aba=aba,
        abas=[{"chave": chave, "rotulo": rotulo} for chave, rotulo in ABAS_ADMIN.items()],
        solicitacoes=selectors.solicitacoes_pendentes(),
        historico=selectors.historico_solicitacoes(),
        auditoria=selectors.auditoria_recente(),
    )
    return render(request, "pages/administracao.html", contexto)


@lru_cache(maxsize=1)
def _documento_requisitos_html() -> str:
    """Markdown → HTML, uma vez por processo (o arquivo muda só no deploy)."""
    texto = DOCUMENTO_REQUISITOS.read_text(encoding="utf-8")
    return markdown_lib.markdown(
        texto,
        extensions=["tables", "fenced_code", "sane_lists", "toc", "attr_list"],
    )


@perfil_requerido(PERFIL_SUPORTE)
def documentacao(request: HttpRequest) -> HttpResponse:
    """Documento de requisitos dentro do sistema (Administração → Documentação)."""
    if not DOCUMENTO_REQUISITOS.exists():
        raise Http404("Documento de requisitos não encontrado.")
    contexto = _contexto(
        "Documento de Requisitos",
        "administracao",
        conteudo=_documento_requisitos_html(),
        arquivo=DOCUMENTO_REQUISITOS.name,
    )
    return render(request, "pages/documentacao.html", contexto)


@perfil_requerido(PERFIL_GESTOR)
def usuarios(request: HttpRequest) -> HttpResponse:
    """CU-02, parte 1: o Gestor registra o pedido; não executa (RN07)."""
    formulario = SolicitacaoAcessoForm(solicitante=request.user)

    if request.method == "POST":
        formulario = SolicitacaoAcessoForm(
            request.POST, solicitante=request.user
        )
        if formulario.is_valid():
            dados = formulario.cleaned_data
            try:
                solicitacao, aviso = servico_acesso.criar_solicitacao(
                    solicitante=request.user,
                    acao=dados["acao"],
                    perfil_solicitado=dados["perfil_solicitado"],
                    justificativa=dados["justificativa"],
                    alvo=dados["alvo"],
                    novo_usuario=(
                        {"nome": dados["nome"], "email": dados["email"]}
                        if not dados["alvo"]
                        else None
                    ),
                    prazo_dias=dados["prazo_dias"],
                    inquilino=dados["inquilino"],
                )
            except ValidationError as exc:
                formulario.add_error(None, " ".join(exc.messages))
            else:
                if aviso:
                    messages.warning(request, aviso)
                else:
                    messages.success(
                        request,
                        f"Solicitação {solicitacao.protocolo} registrada. "
                        "O Suporte Técnico vai executar.",
                    )
                return redirect("usuarios")

    contexto = _contexto(
        "Usuários",
        "usuarios",
        formulario=formulario,
        solicitacoes=selectors.solicitacoes_do_solicitante(request.user),
        usuarios=selectors.usuarios_do_sistema(),
    )
    return render(request, "pages/usuarios.html", contexto)


@perfil_requerido(PERFIL_SUPORTE)
@require_POST
def solicitacao_executar(request: HttpRequest) -> HttpResponse:
    """CU-02, parte 2: o Suporte aplica a concessão ou a revogação."""
    solicitacao = _solicitacao_do_post(request)
    if solicitacao is None:
        return redirect(f"{reverse('administracao')}?aba=usuarios")
    try:
        resultado = servico_acesso.executar_solicitacao(
            solicitacao, request.user
        )
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        texto = f"Solicitação {solicitacao.protocolo} executada."
        if resultado["senha_temporaria"]:
            texto += (
                f" Senha temporária de {resultado['alvo'].email}: "
                f"{resultado['senha_temporaria']} (anote; não será exibida de novo)."
            )
        messages.success(request, texto)
    return redirect(f"{reverse('administracao')}?aba=usuarios")


@perfil_requerido(PERFIL_SUPORTE)
@require_POST
def solicitacao_recusar(request: HttpRequest) -> HttpResponse:
    """A7: recusa com motivo obrigatório, registrado na auditoria."""
    solicitacao = _solicitacao_do_post(request)
    if solicitacao is None:
        return redirect(f"{reverse('administracao')}?aba=usuarios")
    try:
        servico_acesso.recusar_solicitacao(
            solicitacao, request.user, request.POST.get("motivo", "")
        )
    except ValidationError as exc:
        messages.error(request, " ".join(exc.messages))
    else:
        messages.warning(
            request,
            f"Solicitação {solicitacao.protocolo} recusada. "
            "O motivo ficou registrado na auditoria.",
        )
    return redirect(f"{reverse('administracao')}?aba=usuarios")


def _solicitacao_do_post(request: HttpRequest) -> SolicitacaoAcesso | None:
    pk = request.POST.get("solicitacao")
    if not pk:
        messages.error(request, "Selecione uma solicitação na lista.")
        return None
    return get_object_or_404(SolicitacaoAcesso, pk=pk)
