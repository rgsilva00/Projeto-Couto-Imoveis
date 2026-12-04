"""Geração do contrato imutável (CU-01) e o rascunho do Novo Contrato.

O Word é o modelo interno de geração; a via entregue é o PDF, guardado no
PostgreSQL em ``DocumentoGerado.conteudo`` (RN05). PDF e DOCX saem do mesmo
dicionário de dados, então o modelo e a via não divergem.

O rascunho vive na sessão (``RascunhoContrato``): nada é persistido antes de
a geração dar certo. É o que garante o fluxo A5 de §7.4.3.3 — falha na
geração não deixa contrato órfão.
"""

from __future__ import annotations

import hashlib
import io
import re
import unicodedata
from copy import deepcopy
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from xml.sax.saxutils import escape

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from core.auditoria import Evento, registrar_evento
from core.choices import StatusContrato, TipoParte
from core.models import Contrato, ContratoParte, DocumentoGerado, Imovel

CHAVE_SESSAO = "couto_contrato_novo"

MODELOS_PARTE = {
    "locador": "locadores",
    "inquilino": "inquilinos",
}

# Palavras que não identificam o imóvel no nome do arquivo (RN04).
VAZIAS = {
    "R", "RUA", "AV", "AVENIDA", "TRAVESSA", "TV", "ALAMEDA", "ESTRADA",
    "RODOVIA", "LARGO", "PRACA", "PRAÇA", "DAS", "DOS", "DE", "DA", "DO",
    "EM", "NO", "NA", "NOS", "NAS", "AP", "APTO", "APT", "BLOCO", "BL",
    "CASA", "CONJUNTO", "COND", "CONDOMINIO", "CONDOMÍNIO", "ED", "EDIFICIO",
    "EDIFÍCIO", "SALA", "LOJA", "ANDAR", "NATAL", "RN",
}


# ---------------------------------------------------------------------------
# Leitura de datas e valores
# ---------------------------------------------------------------------------


def parse_data(texto: str | None) -> date | None:
    """Aceita ``dd/mm/aaaa`` (tela) e ``aaaa-mm-dd`` (ISO)."""
    if not texto:
        return None
    limpo = texto.strip()
    for formato in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(limpo, formato).date()
        except ValueError:
            continue
    return None


def parse_valor(texto: str | None) -> Decimal | None:
    """Aceita ``1.800,00``, ``1800.00``, ``1800`` e ``R$ 1.800,00``."""
    if not texto:
        return None
    limpo = re.sub(r"[^\d,.-]", "", texto)
    if not limpo:
        return None
    if "," in limpo and "." in limpo:
        if limpo.rfind(",") > limpo.rfind("."):
            limpo = limpo.replace(".", "").replace(",", ".")
        else:
            limpo = limpo.replace(",", "")
    elif "," in limpo:
        limpo = limpo.replace(",", ".")
    try:
        valor = Decimal(limpo)
    except InvalidOperation:
        return None
    if valor < 0 or valor > Decimal("9999999999.99"):
        return None
    return valor.quantize(Decimal("0.01"))


def data_br(valor: date | None) -> str:
    return valor.strftime("%d/%m/%Y") if valor else "—"


def moeda(valor: Decimal | None) -> str:
    if valor is None:
        return "—"
    inteiro, centavos = f"{valor:,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{centavos}"


# ---------------------------------------------------------------------------
# Rascunho do Novo Contrato (sessão)
# ---------------------------------------------------------------------------


class RascunhoContrato:
    """Estado do assistente de 4 etapas, sem tocar no banco até gerar."""

    def __init__(self, session):
        self.session = session
        dados = session.get(CHAVE_SESSAO) or {}
        self.dados = {
            "etapa": int(dados.get("etapa", 1)),
            "max_etapa": int(dados.get("max_etapa", 1)),
            "imovel": dados.get("imovel"),
            "locadores": list(dados.get("locadores", [])),
            "inquilinos": list(dados.get("inquilinos", [])),
            "inicio": dados.get("inicio", ""),
            "fim": dados.get("fim", ""),
            "valor": dados.get("valor", ""),
        }

    # -- persistência -------------------------------------------------------

    def salvar(self) -> None:
        self.session[CHAVE_SESSAO] = deepcopy(self.dados)
        self.session.modified = True

    def limpar(self) -> None:
        self.session.pop(CHAVE_SESSAO, None)
        self.session.modified = True

    # -- leitura ------------------------------------------------------------

    @property
    def etapa(self) -> int:
        return self.dados["etapa"]

    @property
    def max_etapa(self) -> int:
        return self.dados["max_etapa"]

    @property
    def imovel_id(self):
        return self.dados["imovel"]

    def imovel(self):
        if not self.dados["imovel"]:
            return None
        return Imovel.objects.filter(pk=self.dados["imovel"]).first()

    def _por_ids(self, modelo, chave):
        ids = self.dados[chave]
        mapa = modelo.objects.in_bulk(ids)
        return [mapa[pk] for pk in ids if pk in mapa]

    def locadores(self):
        from core.models import Locador

        return self._por_ids(Locador, "locadores")

    def inquilinos(self):
        from core.models import Inquilino

        return self._por_ids(Inquilino, "inquilinos")

    @property
    def inicio(self) -> date | None:
        return parse_data(self.dados["inicio"])

    @property
    def fim(self) -> date | None:
        return parse_data(self.dados["fim"])

    @property
    def valor(self) -> Decimal | None:
        return parse_valor(self.dados["valor"])

    # -- navegação ----------------------------------------------------------

    def ir_para(self, etapa) -> None:
        try:
            etapa = int(etapa)
        except (TypeError, ValueError):
            return
        etapa = min(max(etapa, 1), 4)
        # Não é possível pular para uma etapa ainda não alcançada.
        self.dados["etapa"] = min(etapa, self.dados["max_etapa"])
        self.salvar()

    def avancar(self) -> None:
        if self.dados["etapa"] < 4:
            self.dados["etapa"] += 1
            self.dados["max_etapa"] = max(
                self.dados["max_etapa"], self.dados["etapa"]
            )
            self.salvar()

    def voltar(self) -> None:
        if self.dados["etapa"] > 1:
            self.dados["etapa"] -= 1
            self.salvar()

    # -- edição do rascunho -------------------------------------------------

    def definir_imovel(self, pk) -> str | None:
        if not pk:
            return "Selecione um imóvel cadastrado."
        imovel = Imovel.objects.filter(pk=pk).first()
        if imovel is None:
            return "O imóvel selecionado não existe ou foi arquivado."
        self.dados["imovel"] = imovel.pk
        self.salvar()
        return None

    def adicionar(self, tipo: str, pk) -> str | None:
        chave = MODELOS_PARTE.get(tipo)
        if chave is None:
            return "Tipo de parte inválido."
        if not pk:
            return "Selecione um cadastro na lista."
        try:
            pk = int(pk)
        except (TypeError, ValueError):
            return "Cadastro inválido."
        if pk in self.dados[chave]:
            return None  # idempotente: clicar duas vezes não duplica

        modelo = self._modelo(chave)
        if not modelo.objects.filter(pk=pk).exists():
            return "O cadastro selecionado não existe ou foi arquivado."
        self.dados[chave].append(pk)
        self.salvar()
        return None

    def remover(self, tipo: str, pk) -> None:
        chave = MODELOS_PARTE.get(tipo)
        if chave is None:
            return
        try:
            pk = int(pk)
        except (TypeError, ValueError):
            return
        if pk in self.dados[chave]:
            self.dados[chave].remove(pk)
            self.salvar()

    @staticmethod
    def _modelo(chave):
        if chave == "locadores":
            from core.models import Locador

            return Locador
        from core.models import Inquilino

        return Inquilino

    def definir_vigencia(self, inicio_txt, fim_txt, valor_txt) -> dict:
        erros: dict[str, str] = {}
        inicio = parse_data(inicio_txt)
        fim = parse_data(fim_txt)
        valor = parse_valor(valor_txt)

        if inicio is None:
            erros["inicio"] = "Informe uma data válida no formato dd/mm/aaaa."
        if fim is None:
            erros["fim"] = "Informe uma data válida no formato dd/mm/aaaa."
        if inicio and fim and fim <= inicio:
            erros["fim"] = "O fim da vigência deve ser posterior ao início."
        if valor is None:
            erros["valor"] = "Informe um valor mensal válido."

        if not erros:
            self.dados["inicio"] = inicio.isoformat()
            self.dados["fim"] = fim.isoformat()
            self.dados["valor"] = f"{valor:.2f}"
            self.salvar()
        return erros

    # -- validação por etapa ------------------------------------------------

    def pronto_para(self, etapa: int) -> bool:
        if etapa == 1:
            return self.imovel() is not None
        if etapa == 2:
            return bool(self.locadores())
        if etapa == 3:
            return bool(self.inquilinos())
        return self.pode_gerar

    @property
    def tem_estrutura(self) -> bool:
        """Imóvel e ao menos uma parte de cada tipo (RN03).

        As datas e o valor são preenchidos na própria etapa 4; por isso não
        entram aqui — o ``required`` do formulário e o serviço os validam.
        """
        return bool(self.imovel() and self.locadores() and self.inquilinos())

    @property
    def pode_gerar(self) -> bool:
        return bool(
            self.tem_estrutura
            and self.inicio
            and self.fim
            and self.inicio < self.fim
            and self.valor is not None
        )

    def etapas(self) -> list[dict]:
        rotulos = ["Imóvel", "Locadores", "Inquilinos", "Vigência"]
        return [
            {
                "numero": numero,
                "rotulo": rotulo,
                "disponivel": numero <= self.dados["max_etapa"],
            }
            for numero, rotulo in enumerate(rotulos, start=1)
        ]

    def resumo(self) -> dict:
        locadores = self.locadores()
        inquilinos = self.inquilinos()
        imovel = self.imovel()
        return {
            "imovel": imovel.endereco if imovel else "—",
            "locadores": [locador.nome for locador in locadores],
            "inquilinos": [inquilino.nome for inquilino in inquilinos],
            "inicio": data_br(self.inicio),
            "fim": data_br(self.fim),
            "valor": moeda(self.valor),
            "total_partes": len(locadores) + len(inquilinos),
        }


# ---------------------------------------------------------------------------
# Nome do arquivo (RN04)
# ---------------------------------------------------------------------------


def token_do_imovel(endereco: str) -> str:
    """Extrai a palavra que identifica o imóvel: ``R. das Acácias`` → ``ACACIAS``."""
    texto = unicodedata.normalize("NFKD", endereco or "")
    texto = texto.encode("ascii", "ignore").decode("ascii").upper()
    for token in re.findall(r"[A-Z0-9]+", texto):
        if token.isdigit() or token in VAZIAS or len(token) < 3:
            continue
        return token[:30]
    return "IMOVEL"


def nome_arquivo(contrato: Contrato, versao: int, hoje: date | None = None) -> str:
    """``CPF_Imóvel_vN_AAAAMMDD`` (RN04)."""
    parte = (
        contrato.partes.filter(tipo_parte=TipoParte.INQUILINO)
        .select_related("inquilino")
        .first()
    )
    cpf = re.sub(r"\D", "", parte.inquilino.cpf) if parte else "SEMCPF"
    local = token_do_imovel(contrato.imovel.endereco)
    data = (hoje or timezone.localdate()).strftime("%Y%m%d")
    return f"{cpf}_{local}_v{versao}_{data}.pdf"


# ---------------------------------------------------------------------------
# Documento: Word interno e PDF entregue
# ---------------------------------------------------------------------------


def _partes(contrato: Contrato):
    locadores, inquilinos = [], []
    for parte in contrato.partes.select_related("inquilino", "locador"):
        if parte.locador_id:
            locadores.append(parte.locador)
        elif parte.inquilino_id:
            inquilinos.append(parte.inquilino)
    return locadores, inquilinos


def _documento(pessoa) -> str:
    return getattr(pessoa, "cpf", None) or getattr(pessoa, "cpf_cnpj", "")


def renderizar_docx(contrato: Contrato) -> bytes:
    """Modelo Word interno (RN05). Não é armazenado; o PDF é a via."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Pt

    locadores, inquilinos = _partes(contrato)
    documento = Document()
    normal = documento.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)

    titulo = documento.add_paragraph()
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo.add_run("CONTRATO DE LOCAÇÃO DE IMÓVEL").bold = True

    documento.add_paragraph(
        f"{contrato.numero} · versão {contrato.versao_atual} · "
        f"emitido em {data_br(timezone.localdate())}"
    ).alignment = WD_ALIGN_PARAGRAPH.CENTER

    documento.add_heading("Imóvel", level=2)
    documento.add_paragraph(
        f"{contrato.imovel.endereco} — matrícula {contrato.imovel.matricula} "
        f"({contrato.imovel.get_tipo_display()})."
    )

    documento.add_heading("Locadores", level=2)
    for locador in locadores:
        documento.add_paragraph(
            f"{locador.nome} — {_documento(locador)} — {locador.endereco}"
        )

    documento.add_heading("Inquilinos", level=2)
    for inquilino in inquilinos:
        documento.add_paragraph(
            f"{inquilino.nome} — {_documento(inquilino)} — {inquilino.endereco}"
        )

    documento.add_heading("Vigência e valor", level=2)
    documento.add_paragraph(
        f"Vigência de {data_br(contrato.vigencia_inicio)} a "
        f"{data_br(contrato.vigencia_fim)}; valor mensal de "
        f"{moeda(contrato.valor)}."
    )

    documento.add_heading("Cláusulas", level=2)
    for titulo_clausula, texto in CLAUSULAS:
        paragrafo = documento.add_paragraph()
        paragrafo.add_run(f"{titulo_clausula}. ").bold = True
        paragrafo.add_run(texto)

    documento.add_paragraph(
        "Documento gerado eletronicamente. A via oficial é o PDF; "
        "correções geram uma nova versão (RN01)."
    )

    buffer = io.BytesIO()
    documento.save(buffer)
    return buffer.getvalue()


CLAUSULAS = [
    (
        "Cláusula 1ª — Objeto",
        "O locador cede ao inquilino o imóvel identificado neste contrato, "
        "destinado exclusivamente ao uso residencial ou comercial declarado.",
    ),
    (
        "Cláusula 2ª — Prazo",
        "A locação vigorará pelo prazo indicado no quadro de vigência, "
        "independentemente de aviso, findo o qual o inquilino devolverá o imóvel.",
    ),
    (
        "Cláusula 3ª — Valor",
        "O aluguel mensal é o valor indicado neste contrato, pago até o dia 5 "
        "do mês seguinte ao vencido, sob pena de multa e juros legais.",
    ),
    (
        "Cláusula 4ª — Reajuste",
        "O valor será reajustado anualmente pelo índice oficial de reajuste "
        "de locação, salvo acordo escrito entre as partes.",
    ),
    (
        "Cláusula 5ª — Rescisão",
        "A rescisão observará a legislação aplicável e o aviso prévio nela "
        "previsto, respondendo a parte inadimplente pelas perdas e danos.",
    ),
    (
        "Cláusula 6ª — Imutabilidade",
        "Este contrato foi gerado eletronicamente e é imutável. Qualquer "
        "correção exige a emissão de nova versão, preservada a anterior.",
    ),
]


def _estilos_pdf():
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
    from reportlab.lib.styles import ParagraphStyle

    return {
        "marca": ParagraphStyle(
            "marca", fontName="Helvetica-Bold", fontSize=9,
            textColor=colors.HexColor("#1F6B54"), spaceAfter=2,
        ),
        "titulo": ParagraphStyle(
            "titulo", fontName="Helvetica-Bold", fontSize=15,
            alignment=TA_CENTER, spaceAfter=2,
        ),
        "subtitulo": ParagraphStyle(
            "subtitulo", fontName="Helvetica", fontSize=9,
            alignment=TA_CENTER, textColor=colors.HexColor("#58587F"),
        ),
        "secao": ParagraphStyle(
            "secao", fontName="Helvetica-Bold", fontSize=10.5,
            textColor=colors.HexColor("#162230"), spaceBefore=10, spaceAfter=4,
        ),
        "corpo": ParagraphStyle(
            "corpo", fontName="Helvetica", fontSize=9.5, leading=14,
            alignment=TA_JUSTIFY,
        ),
        "rotulo": ParagraphStyle(
            "rotulo", fontName="Helvetica-Bold", fontSize=9,
            textColor=colors.HexColor("#3C3939"),
        ),
        "parte": ParagraphStyle(
            "parte", fontName="Helvetica", fontSize=9, leading=13,
        ),
        "assinatura": ParagraphStyle(
            "assinatura", fontName="Helvetica", fontSize=9,
            alignment=TA_CENTER, spaceBefore=28,
        ),
        "nota": ParagraphStyle(
            "nota", fontName="Helvetica-Oblique", fontSize=8,
            textColor=colors.HexColor("#58587F"), spaceBefore=14,
        ),
    }


def renderizar_pdf(contrato: Contrato, versao: int | None = None) -> bytes:
    """PDF da via entregue (RN05), montado a partir dos mesmos dados do Word."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    versao = versao or contrato.versao_atual
    estilos = _estilos_pdf()
    locadores, inquilinos = _partes(contrato)
    buffer = io.BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=22 * mm,
        rightMargin=20 * mm,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        title=f"Contrato {contrato.numero} v{versao}",
        author="Couto Imóveis",
        subject="Contrato de locação de imóvel",
    )

    historia = [
        Paragraph("COUTO IMÓVEIS", estilos["marca"]),
        Paragraph("CONTRATO DE LOCAÇÃO DE IMÓVEL", estilos["titulo"]),
        Paragraph(
            f"{escape(contrato.numero)} · versão {versao} · emitido em "
            f"{data_br(timezone.localdate())}",
            estilos["subtitulo"],
        ),
        Spacer(1, 6 * mm),
    ]

    quadro = [
        ("Imóvel", contrato.imovel.endereco),
        ("Matrícula", contrato.imovel.matricula),
        ("Tipo", contrato.imovel.get_tipo_display()),
        (
            "Vigência",
            f"{data_br(contrato.vigencia_inicio)} a "
            f"{data_br(contrato.vigencia_fim)}",
        ),
        ("Valor mensal", moeda(contrato.valor)),
    ]
    tabela = Table(
        [
            [
                Paragraph(f"<b>{escape(rotulo)}</b>", estilos["rotulo"]),
                Paragraph(escape(str(valor)), estilos["corpo"]),
            ]
            for rotulo, valor in quadro
        ],
        colWidths=[33 * mm, 122 * mm],
    )
    tabela.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("LINEBELOW", (0, 0), (-1, -2), 0.25, colors.HexColor("#E0E0EA")),
            ]
        )
    )
    historia.append(tabela)

    def bloco_partes(titulo, pessoas):
        linhas = [Paragraph(f"<b>{escape(titulo)}</b>", estilos["secao"])]
        if not pessoas:
            linhas.append(Paragraph("—", estilos["parte"]))
        for pessoa in pessoas:
            linhas.append(
                Paragraph(
                    f"<b>{escape(pessoa.nome)}</b> · "
                    f"{escape(_documento(pessoa))}<br/>"
                    f"<font size=8 color='#58587F'>{escape(pessoa.endereco)}</font>",
                    estilos["parte"],
                )
            )
            linhas.append(Spacer(1, 2 * mm))
        return linhas

    historia.append(Paragraph("PARTES", estilos["secao"]))
    historia.extend(bloco_partes("Locadores", locadores))
    historia.extend(bloco_partes("Inquilinos", inquilinos))

    historia.append(Paragraph("CLÁUSULAS", estilos["secao"]))
    for titulo_clausula, texto in CLAUSULAS:
        historia.append(
            Paragraph(
                f"<b>{escape(titulo_clausula)}</b> {escape(texto)}",
                estilos["corpo"],
            )
        )
        historia.append(Spacer(1, 2 * mm))

    assinaturas = []
    for pessoa in locadores + inquilinos:
        assinaturas.append(
            Paragraph(
                "________________________________________<br/>"
                f"{escape(pessoa.nome)}<br/>"
                f"<font size=8 color='#58587F'>{escape(_documento(pessoa))}</font>",
                estilos["assinatura"],
            )
        )
    historia.append(KeepTogether([Paragraph("ASSINATURAS", estilos["secao"])] + assinaturas))
    historia.append(
        Paragraph(
            "Documento gerado eletronicamente. A via oficial é este PDF, "
            "que abre, imprime e baixa, mas não se edita. Correções geram "
            "uma nova versão, preservada a anterior (RN01/RN05).",
            estilos["nota"],
        )
    )

    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#E0E0EA"))
        canvas.line(22 * mm, 14 * mm, A4[0] - 20 * mm, 14 * mm)
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#58587F"))
        canvas.drawString(
            22 * mm,
            10 * mm,
            f"{contrato.numero} · v{versao} · documento imutável (RN01)",
        )
        canvas.drawRightString(
            A4[0] - 20 * mm, 10 * mm, f"Página {doc.page}"
        )
        canvas.restoreState()

    documento.build(historia, onFirstPage=rodape, onLaterPages=rodape)
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# Serviço de geração
# ---------------------------------------------------------------------------


class GeracaoContratoService:
    """Gera e versiona contratos (§8.4.5.1)."""

    @transaction.atomic
    def gerar(
        self,
        *,
        usuario,
        imovel,
        locadores,
        inquilinos,
        inicio: date,
        fim: date,
        valor: Decimal,
    ) -> tuple[Contrato, DocumentoGerado]:
        self._validar(imovel, locadores, inquilinos, inicio, fim, valor)

        contrato = Contrato.objects.create(
            numero=self._proximo_numero(),
            imovel=imovel,
            vigencia_inicio=inicio,
            vigencia_fim=fim,
            valor=valor,
            status=StatusContrato.GERADO,
            versao_atual=1,
            imutavel=True,
            criado_por=usuario,
        )
        for locador in locadores:
            ContratoParte.objects.create(
                contrato=contrato,
                tipo_parte=TipoParte.LOCADOR,
                locador=locador,
            )
        for inquilino in inquilinos:
            ContratoParte.objects.create(
                contrato=contrato,
                tipo_parte=TipoParte.INQUILINO,
                inquilino=inquilino,
            )

        documento = self.emitir_documento(contrato, usuario, versao=1)
        registrar_evento(
            usuario=usuario,
            evento=Evento.CONTRATO_GERADO,
            entidade="Contrato",
            entidade_id=contrato.pk,
            detalhe={
                "numero": contrato.numero,
                "versao": 1,
                "arquivo": documento.nome_arquivo,
                "hash": documento.hash_sha256,
                "imovel": contrato.imovel.endereco,
                "locadores": [locador.nome for locador in locadores],
                "inquilinos": [inquilino.nome for inquilino in inquilinos],
            },
        )
        return contrato, documento

    @transaction.atomic
    def nova_versao(self, contrato: Contrato, usuario) -> DocumentoGerado:
        """Reemite o mesmo contrato como ``vN+1`` (RN01, A6 de §7.4.3.3)."""
        contrato = Contrato.all_objects.select_for_update().get(pk=contrato.pk)
        proxima = contrato.versao_atual + 1
        documento = self.emitir_documento(contrato, usuario, versao=proxima)
        # ``Contrato.save()`` recusa UPDATE depois da geração; a camada de
        # serviço é a única autorizada a escrever, e só neste campo.
        Contrato.all_objects.filter(pk=contrato.pk).update(versao_atual=proxima)
        registrar_evento(
            usuario=usuario,
            evento=Evento.CONTRATO_NOVA_VERSAO,
            entidade="Contrato",
            entidade_id=contrato.pk,
            detalhe={
                "numero": contrato.numero,
                "versao_anterior": proxima - 1,
                "versao": proxima,
                "arquivo": documento.nome_arquivo,
                "hash": documento.hash_sha256,
            },
        )
        contrato.versao_atual = proxima
        return documento

    def emitir_documento(
        self, contrato: Contrato, usuario, *, versao: int
    ) -> DocumentoGerado:
        """Renderiza Word (modelo) e PDF (via) e persiste só o PDF."""
        renderizar_docx(contrato)  # RN05: o Word é o modelo interno
        pdf = renderizar_pdf(contrato, versao)
        return DocumentoGerado.objects.create(
            contrato=contrato,
            versao=versao,
            nome_arquivo=nome_arquivo(contrato, versao),
            hash_sha256=hashlib.sha256(pdf).hexdigest(),
            conteudo=pdf,
            gerado_por=usuario,
        )

    # -- internos -----------------------------------------------------------

    @staticmethod
    def _validar(imovel, locadores, inquilinos, inicio, fim, valor) -> None:
        if imovel is None:
            raise ValidationError("Selecione um imóvel cadastrado.")
        if not locadores:
            raise ValidationError("Adicione ao menos 1 locador (RN03).")
        if not inquilinos:
            raise ValidationError("Adicione ao menos 1 inquilino (RN03).")
        if inicio is None or fim is None:
            raise ValidationError("Informe o início e o fim da vigência.")
        if fim <= inicio:
            raise ValidationError(
                "O fim da vigência deve ser posterior ao início."
            )
        if valor is None or valor < 0:
            raise ValidationError("Informe um valor mensal válido.")
        if len({locador.pk for locador in locadores}) != len(locadores):
            raise ValidationError("Há locador repetido no contrato.")
        if len({inquilino.pk for inquilino in inquilinos}) != len(inquilinos):
            raise ValidationError("Há inquilino repetido no contrato.")

    @staticmethod
    def _proximo_numero() -> str:
        maior = 0
        numeros = Contrato.all_objects.filter(
            numero__startswith="CTR-"
        ).values_list("numero", flat=True)
        for numero in numeros:
            try:
                maior = max(maior, int(numero.split("-", 1)[1]))
            except (IndexError, ValueError):
                continue
        return f"CTR-{maior + 1:05d}"
