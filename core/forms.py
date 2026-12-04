"""Formulários dos cadastros de partes e imóveis (EU-01).

Os modelos já carregam a validação de CPF/CNPJ; aqui o foco é a experiência:
rótulos do wireframe, campos obrigatórios e mensagens de unicidade que
apontam para o cadastro existente em vez de um erro genérico.
"""

from __future__ import annotations

from django import forms

from core.choices import AcaoAcesso, Perfil, TipoImovel
from core.models import Imovel, Inquilino, Locador, Usuario
from core.services.acesso import PRAZO_MAXIMO_DIAS


class CamposCoutoMixin:
    """Aplica o foco inicial só quando o formulário está vazio (Novo)."""

    def __init__(self, *args, autofocus: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        if autofocus and self.fields:
            primeiro = next(iter(self.fields.values()))
            primeiro.widget.attrs["autofocus"] = True


class InquilinoForm(CamposCoutoMixin, forms.ModelForm):
    contato = forms.CharField(
        label="Contato",
        max_length=60,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "inputmode": "tel",
                "placeholder": "(84) 9…",
                "autocomplete": "off",
            }
        ),
        error_messages={"required": "Informe um telefone ou e-mail de contato."},
    )

    class Meta:
        model = Inquilino
        fields = ("nome", "cpf", "contato", "endereco")
        labels = {
            "nome": "Nome completo",
            "cpf": "CPF",
            "endereco": "Endereço",
        }
        widgets = {
            "nome": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "maxlength": 150,
                }
            ),
            "cpf": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "inputmode": "numeric",
                    "placeholder": "000.000.000-00",
                    "autocomplete": "off",
                    "maxlength": 14,
                    "data-valida-documento": "cpf",
                }
            ),
            "endereco": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }
        error_messages = {
            "nome": {"required": "Informe o nome completo."},
            "cpf": {
                "required": "Informe o CPF.",
                "unique": "Já existe um cadastro com este CPF.",
            },
            "endereco": {"required": "Informe o endereço."},
        }

    def clean_nome(self) -> str:
        return self.cleaned_data["nome"].strip()

    def clean_endereco(self) -> str:
        return self.cleaned_data["endereco"].strip()


class LocadorForm(CamposCoutoMixin, forms.ModelForm):
    contato = forms.CharField(
        label="Contato",
        max_length=60,
        required=True,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "inputmode": "tel",
                "placeholder": "(84) 9…",
                "autocomplete": "off",
            }
        ),
        error_messages={"required": "Informe um telefone ou e-mail de contato."},
    )

    class Meta:
        model = Locador
        fields = ("nome", "cpf_cnpj", "contato", "endereco")
        labels = {
            "nome": "Nome completo",
            "cpf_cnpj": "CPF / CNPJ",
            "endereco": "Endereço",
        }
        widgets = {
            "nome": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "off",
                    "maxlength": 150,
                }
            ),
            "cpf_cnpj": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "inputmode": "numeric",
                    "placeholder": "CPF ou CNPJ",
                    "autocomplete": "off",
                    "maxlength": 18,
                    "data-valida-documento": "documento",
                }
            ),
            "endereco": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }
        error_messages = {
            "nome": {"required": "Informe o nome completo."},
            "cpf_cnpj": {
                "required": "Informe o CPF ou CNPJ.",
                "unique": "Já existe um cadastro com este CPF/CNPJ.",
            },
            "endereco": {"required": "Informe o endereço."},
        }

    def clean_nome(self) -> str:
        return self.cleaned_data["nome"].strip()

    def clean_endereco(self) -> str:
        return self.cleaned_data["endereco"].strip()


class ImovelForm(CamposCoutoMixin, forms.ModelForm):
    tipo = forms.ChoiceField(
        label="Tipo",
        choices=[("", "Selecione…"), *TipoImovel.choices],
        required=True,
        widget=forms.Select(attrs={"class": "form-select"}),
        error_messages={"required": "Escolha o tipo do imóvel."},
    )

    class Meta:
        model = Imovel
        fields = ("endereco", "tipo", "matricula")
        labels = {"endereco": "Endereço", "matricula": "Matrícula"}
        widgets = {
            "endereco": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "matricula": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "00000",
                    "autocomplete": "off",
                    "maxlength": 40,
                }
            ),
        }
        error_messages = {
            "endereco": {"required": "Informe o endereço do imóvel."},
            "matricula": {
                "required": "Informe a matrícula.",
                "unique": "Já existe um imóvel com esta matrícula.",
            },
        }

    def clean_endereco(self) -> str:
        return self.cleaned_data["endereco"].strip()

    def clean_matricula(self) -> str:
        return self.cleaned_data["matricula"].strip()


class SolicitacaoAcessoForm(CamposCoutoMixin, forms.Form):
    """Pedido de concessão/revogação feito pelo Gestor (CU-02, parte 1).

    O formulário só coleta o pedido: quem aplica é o Suporte Técnico. O
    usuário-alvo pode ser um cadastro existente ou nascer da solicitação.
    """

    alvo = forms.ModelChoiceField(
        label="Usuário existente",
        queryset=Usuario.objects.order_by("first_name", "username"),
        required=False,
        empty_label="— Novo usuário —",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    nome = forms.CharField(
        label="Nome do novo usuário",
        max_length=150,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Nome completo",
                "autocomplete": "off",
            }
        ),
    )
    email = forms.EmailField(
        label="E-mail do novo usuário",
        required=False,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "nome@empresa.com",
                "autocomplete": "off",
            }
        ),
    )
    acao = forms.ChoiceField(
        label="Ação",
        choices=AcaoAcesso.choices,
        initial=AcaoAcesso.CONCEDER,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    perfil_solicitado = forms.ChoiceField(
        label="Perfil",
        choices=Perfil.choices,
        initial=Perfil.OPERACIONAL,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    prazo_dias = forms.IntegerField(
        label="Prazo (dias)",
        required=False,
        min_value=1,
        max_value=PRAZO_MAXIMO_DIAS,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "placeholder": "90",
                "inputmode": "numeric",
            }
        ),
        help_text="Obrigatório ao conceder o perfil Operacional (RN09).",
    )
    inquilino = forms.ModelChoiceField(
        label="Inquilino vinculado",
        queryset=Inquilino.objects.order_by("nome"),
        required=False,
        empty_label="— Selecione —",
        widget=forms.Select(attrs={"class": "form-select"}),
        help_text="Obrigatório ao conceder o perfil Inquilino (RN02).",
    )
    justificativa = forms.CharField(
        label="Justificativa",
        required=True,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "Por que este acesso é necessário?",
            }
        ),
        error_messages={"required": "A justificativa é obrigatória (A3)."},
    )

    def __init__(self, *args, solicitante=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.solicitante = solicitante
        if solicitante is not None:
            self.fields["alvo"].queryset = Usuario.objects.exclude(
                pk=solicitante.pk
            ).order_by("first_name", "username")

    def clean_justificativa(self) -> str:
        texto = (self.cleaned_data.get("justificativa") or "").strip()
        if not texto:
            raise forms.ValidationError("A justificativa é obrigatória (A3).")
        return texto

    def clean(self):
        dados = super().clean()
        alvo = dados.get("alvo")
        nome = (dados.get("nome") or "").strip()
        email = (dados.get("email") or "").strip()

        if alvo and (nome or email):
            raise forms.ValidationError(
                "Escolha um usuário existente ou informe os dados do novo — "
                "não os dois."
            )
        if not alvo and not (nome and email):
            raise forms.ValidationError(
                "Selecione o usuário existente ou informe nome e e-mail do novo."
            )
        if not alvo and email and Usuario.objects.filter(email__iexact=email).exists():
            self.add_error("email", "Já existe um usuário com este e-mail.")

        acao = dados.get("acao")
        perfil = dados.get("perfil_solicitado")
        prazo = dados.get("prazo_dias")

        if acao == AcaoAcesso.CONCEDER and perfil == Perfil.OPERACIONAL and not prazo:
            self.add_error(
                "prazo_dias", "Conceder o perfil Operacional exige prazo (RN09)."
            )
        if acao != AcaoAcesso.CONCEDER or perfil != Perfil.OPERACIONAL:
            dados["prazo_dias"] = None

        if acao == AcaoAcesso.CONCEDER and perfil == Perfil.INQUILINO:
            vinculo = dados.get("inquilino") or getattr(
                alvo, "inquilino_vinculado", None
            )
            if vinculo is None:
                self.add_error(
                    "inquilino",
                    "Vincule o usuário a um inquilino para conceder este perfil.",
                )
        return dados
