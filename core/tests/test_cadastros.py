"""CRUD persistente de cadastros: criar, editar, listar e arquivar (EU-01)."""

from __future__ import annotations

from django.test import TestCase
from django.urls import reverse

from core.auditoria import Evento
from core.choices import TipoParte
from core.models import Imovel, Inquilino, Locador, LogAuditoria
from core.tests.base import DominioTestMixin


class CadastroBaseTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.gestor)

    def _post(self, tipo: str, dados: dict, editar=None, **kwargs):
        url = f"{reverse('cadastros')}?tipo={tipo}"
        if editar is not None:
            url += f"&editar={editar}"
        return self.client.post(url, dados, **kwargs)

    def _inquilino(self, **extra):
        dados = {
            "nome": "Carlos Nunes",
            "cpf": "555.666.777-20",
            "contato": "(84) 95555-4444",
            "endereco": "R. Potiguar, 45, Natal/RN",
        }
        dados.update(extra)
        return dados

    def _locador(self, **extra):
        dados = {
            "nome": "Empresa Alfa Ltda.",
            "cpf_cnpj": "11.222.333/0001-81",
            "contato": "(84) 93333-2222",
            "endereco": "Av. Comercial, 10, Natal/RN",
        }
        dados.update(extra)
        return dados

    def _imovel(self, **extra):
        dados = {
            "endereco": "R. Nova, 77, Natal/RN",
            "tipo": "COMERCIAL",
            "matricula": "MAT-NOVA-77",
        }
        dados.update(extra)
        return dados


class CriacaoTests(CadastroBaseTests):
    def test_cria_inquilino_formata_cpf_e_audita(self):
        resposta = self._post("inquilino", self._inquilino(cpf="55566677720"))

        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=inquilino&salvo=1",
            fetch_redirect_response=False,
        )
        pessoa = Inquilino.objects.get(cpf="555.666.777-20")
        self.assertEqual(pessoa.nome, "Carlos Nunes")

        log = LogAuditoria.objects.get(
            evento=Evento.CADASTRO_CRIADO, entidade_id=pessoa.pk
        )
        self.assertEqual(log.entidade, "Inquilino")
        self.assertEqual(log.usuario, self.gestor)
        self.assertEqual(log.detalhe["nome"], "Carlos Nunes")

    def test_cria_locador_com_cnpj(self):
        resposta = self._post("locador", self._locador(cpf_cnpj="11222333000181"))

        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=locador&salvo=1",
            fetch_redirect_response=False,
        )
        empresa = Locador.objects.get(cpf_cnpj="11.222.333/0001-81")
        self.assertEqual(empresa.nome, "Empresa Alfa Ltda.")

    def test_cria_imovel(self):
        resposta = self._post("imovel", self._imovel())

        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=imovel&salvo=1",
            fetch_redirect_response=False,
        )
        imovel = Imovel.objects.get(matricula="MAT-NOVA-77")
        self.assertEqual(imovel.get_tipo_display(), "Comercial")

    def test_sucesso_aparece_como_mensagem_apos_redirect(self):
        resposta = self._post("inquilino", self._inquilino(), follow=True)
        self.assertContains(resposta, "Inquilino cadastrado com sucesso.")

    def test_formulario_salvo_volta_vazio_para_cadastrar_outro(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "salvo": "1"}
        )
        self.assertIsNone(resposta.context["form"]["nome"].value())
        self.assertFalse(resposta.context["editando"])


class ValidacaoTests(CadastroBaseTests):
    def test_cpf_invalido_nao_salva_e_mostra_erro_no_campo(self):
        resposta = self._post(
            "inquilino", self._inquilino(cpf="123.456.789-00")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "CPF inválido")
        self.assertFalse(
            Inquilino.objects.filter(nome="Carlos Nunes").exists()
        )
        self.assertIn("cpf", resposta.context["form"].errors)

    def test_cnpj_invalido_nao_salva(self):
        resposta = self._post(
            "locador", self._locador(cpf_cnpj="11.222.333/0001-80")
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "CPF ou CNPJ inválido")
        self.assertFalse(
            Locador.objects.filter(nome="Empresa Alfa Ltda.").exists()
        )

    def test_campos_obrigatorios_sao_cobrados(self):
        resposta = self._post("inquilino", {})
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Informe o nome completo.")
        self.assertContains(resposta, "Informe o CPF.")
        self.assertContains(resposta, "Informe um telefone ou e-mail de contato.")
        self.assertContains(resposta, "Informe o endereço.")

    def test_cpf_duplicado_mostra_o_cadastro_existente(self):
        resposta = self._post(
            "inquilino", self._inquilino(cpf="123.456.789-09")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Já existe um cadastro com este CPF.")
        self.assertContains(
            resposta,
            f"{reverse('cadastros')}?tipo=inquilino&amp;editar={self.maria.pk}",
        )
        self.assertEqual(resposta.context["existente"].pk, self.maria.pk)

    def test_cpf_duplicado_sem_mascara_tambem_e_barrado(self):
        resposta = self._post(
            "inquilino", self._inquilino(cpf="12345678909")
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Já existe um cadastro com este CPF.")
        self.assertEqual(Inquilino.objects.filter(cpf="123.456.789-09").count(), 1)

    def test_cpf_duplicado_marca_o_campo_como_invalido(self):
        resposta = self._post(
            "inquilino", self._inquilino(cpf="123.456.789-09")
        )
        self.assertContains(resposta, 'aria-invalid="true"')
        self.assertContains(resposta, 'class="field-error"')

    def test_cnpj_duplicado_e_barrado(self):
        resposta = self._post(
            "locador", self._locador(cpf_cnpj="987.654.321-00")
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta, "Já existe um cadastro com este CPF/CNPJ."
        )

    def test_matricula_duplicada_e_barrada(self):
        resposta = self._post("imovel", self._imovel(matricula="MAT-TESTE-1"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(
            resposta, "Já existe um imóvel com esta matrícula."
        )

    def test_editar_com_documento_de_outra_pessoa_e_barrado(self):
        resposta = self._post(
            "inquilino",
            self._inquilino(nome="Maria Silva", cpf="321.654.987-91"),
            editar=self.maria.pk,
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Já existe um cadastro com este CPF.")
        self.maria.refresh_from_db()
        self.assertEqual(self.maria.cpf, "123.456.789-09")


class EdicaoTests(CadastroBaseTests):
    def test_edicao_preserva_pk_e_vinculos_do_contrato(self):
        parte = self.contrato.partes.get(tipo_parte=TipoParte.INQUILINO)

        resposta = self._post(
            "inquilino",
            self._inquilino(
                nome="Maria Silva Souza",
                cpf="123.456.789-09",
                contato="(84) 99999-0000",
                endereco="R. das Acácias, 302, Natal/RN",
            ),
            editar=self.maria.pk,
        )

        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=inquilino&editado=1",
            fetch_redirect_response=False,
        )
        self.maria.refresh_from_db()
        self.assertEqual(self.maria.nome, "Maria Silva Souza")

        parte.refresh_from_db()
        self.assertEqual(parte.inquilino_id, self.maria.pk)
        self.assertEqual(self.contrato.documentos.count(), 1)

        log = LogAuditoria.objects.get(
            evento=Evento.CADASTRO_ATUALIZADO, entidade_id=self.maria.pk
        )
        self.assertIn("nome", log.detalhe["campos"])

    def test_edicao_preenche_o_formulario(self):
        resposta = self.client.get(
            reverse("cadastros"),
            {"tipo": "inquilino", "editar": self.maria.pk},
        )
        self.assertTrue(resposta.context["editando"])
        self.assertEqual(
            resposta.context["form"]["nome"].value(), "Maria Silva"
        )
        self.assertContains(resposta, "não altera")

    def test_editar_locador_e_imovel(self):
        self.client.post(
            f"{reverse('cadastros')}?tipo=locador&editar={self.joao.pk}",
            self._locador(
                nome="João Costa Filho",
                cpf_cnpj="987.654.321-00",
                endereco="Av. Rio Branco, 1200, Natal/RN",
            ),
        )
        self.joao.refresh_from_db()
        self.assertEqual(self.joao.nome, "João Costa Filho")

        self.client.post(
            f"{reverse('cadastros')}?tipo=imovel&editar={self.imovel.pk}",
            self._imovel(
                endereco="R. das Acácias, 302, Natal/RN",
                tipo="RESIDENCIAL",
                matricula="MAT-TESTE-1",
            ),
        )
        self.imovel.refresh_from_db()
        self.assertEqual(self.imovel.get_tipo_display(), "Residencial")


class ArquivamentoTests(CadastroBaseTests):
    def test_arquiva_logicamente_e_audita(self):
        resposta = self.client.post(
            reverse("cadastro_arquivar"),
            {"tipo": "inquilino", "pk": self.maria.pk},
        )

        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=inquilino&arquivado=1",
            fetch_redirect_response=False,
        )
        self.assertFalse(Inquilino.objects.filter(pk=self.maria.pk).exists())

        arquivada = Inquilino.all_objects.get(pk=self.maria.pk)
        self.assertTrue(arquivada.excluido)
        self.assertIsNotNone(arquivada.excluido_em)

        log = LogAuditoria.objects.get(
            evento=Evento.CADASTRO_ARQUIVADO, entidade_id=self.maria.pk
        )
        self.assertEqual(log.detalhe["nome"], "Maria Silva")

    def test_arquivado_some_da_lista_mas_o_contrato_continua(self):
        self.client.post(
            reverse("cadastro_arquivar"),
            {"tipo": "inquilino", "pk": self.maria.pk},
        )

        resposta = self.client.get(reverse("cadastros"), {"tipo": "inquilino"})
        self.assertEqual(
            [linha["principal"] for linha in resposta.context["linhas"]],
            ["Ana Lima"],
        )

        parte = self.contrato.partes.get(tipo_parte=TipoParte.INQUILINO)
        self.assertEqual(parte.inquilino.nome, "Maria Silva")

    def test_arquivado_nao_abre_para_edicao(self):
        self.maria.delete()
        resposta = self.client.get(
            reverse("cadastros"),
            {"tipo": "inquilino", "editar": self.maria.pk},
        )
        self.assertEqual(resposta.status_code, 404)

    def test_recadastrar_documento_arquivado_avisa(self):
        self.maria.delete()

        resposta = self._post(
            "inquilino", self._inquilino(cpf="123.456.789-09")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "arquivado")
        self.assertEqual(
            Inquilino.all_objects.filter(cpf="123.456.789-09").count(), 1
        )
        self.assertTrue(resposta.context["existente"].excluido)

    def test_arquivar_exige_post(self):
        resposta = self.client.get(reverse("cadastro_arquivar"))
        self.assertEqual(resposta.status_code, 405)

    def test_arquivar_inexistente_devolve_404(self):
        resposta = self.client.post(
            reverse("cadastro_arquivar"),
            {"tipo": "inquilino", "pk": 999999},
        )
        self.assertEqual(resposta.status_code, 404)


class ListaTests(CadastroBaseTests):
    def test_lista_mostra_os_registros_do_tipo(self):
        resposta = self.client.get(reverse("cadastros"), {"tipo": "inquilino"})
        self.assertEqual(resposta.context["total"], 2)
        self.assertContains(resposta, "Maria Silva")
        self.assertContains(resposta, "Ana Lima")
        self.assertNotContains(resposta, "João Costa")

    def test_abas_mostram_a_contagem_de_cada_tipo(self):
        resposta = self.client.get(reverse("cadastros"))
        totais = {aba["tipo"]: aba["total"] for aba in resposta.context["abas"]}
        self.assertEqual(totais, {"inquilino": 2, "locador": 1, "imovel": 2})

    def test_busca_por_nome(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "q": "ana"}
        )
        self.assertEqual(resposta.context["total"], 1)
        self.assertContains(resposta, "Ana Lima")
        self.assertNotContains(resposta, "Maria Silva")

    def test_busca_por_cpf(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "q": "12345678909"}
        )
        self.assertEqual(resposta.context["total"], 1)
        self.assertContains(resposta, "Maria Silva")

    def test_busca_por_contato(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "q": "99999"}
        )
        self.assertEqual(resposta.context["total"], 1)
        self.assertContains(resposta, "Maria Silva")

    def test_busca_de_imovel_por_matricula(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "imovel", "q": "TESTE-2"}
        )
        self.assertEqual(resposta.context["total"], 1)
        self.assertContains(resposta, "Av. Rio Branco")

    def test_busca_sem_resultado_mostra_estado_vazio(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "q": "inexistente"}
        )
        self.assertEqual(resposta.context["total"], 0)
        self.assertContains(resposta, "Nenhum resultado para")


class ValidacaoNoClienteTests(CadastroBaseTests):
    """O aviso de CPF/CNPJ no blur depende do gancho ``data-valida-documento``."""

    def test_inquilino_marca_o_cpf_para_validacao_no_blur(self):
        resposta = self.client.get(reverse("cadastros"), {"tipo": "inquilino"})
        self.assertContains(resposta, 'data-valida-documento="cpf"')

    def test_locador_marca_o_documento_para_validacao_no_blur(self):
        resposta = self.client.get(reverse("cadastros"), {"tipo": "locador"})
        self.assertContains(resposta, 'data-valida-documento="documento"')

    def test_estaticos_carregam_com_versao_para_evitar_cache(self):
        resposta = self.client.get(reverse("cadastros"), {"tipo": "inquilino"})
        self.assertContains(resposta, "css/couto.css?v=")
        self.assertContains(resposta, "js/couto.js?v=")


class AcessoAosCadastrosTests(DominioTestMixin, TestCase):
    def test_anonimo_vai_para_o_login(self):
        resposta = self.client.get(reverse("cadastros"))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta["Location"].startswith(reverse("login")))

    def test_suporte_nao_abre_nem_arquiva(self):
        self.client.force_login(self.suporte)
        self.assertEqual(
            self.client.get(reverse("cadastros")).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                reverse("cadastro_arquivar"),
                {"tipo": "inquilino", "pk": self.maria.pk},
            ).status_code,
            403,
        )
        self.assertTrue(Inquilino.objects.filter(pk=self.maria.pk).exists())

    def test_inquilino_nao_abre_cadastros(self):
        self.client.force_login(self.inquilino_user)
        self.assertEqual(
            self.client.get(reverse("cadastros")).status_code, 403
        )
