"""As telas respondem, renderizam o layout correto e mostram dados reais."""

from __future__ import annotations

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from core.models import Inquilino
from core.tests.base import DominioTestMixin

Usuario = get_user_model()


class HealthTests(SimpleTestCase):
    def test_health_responde_json_de_ok(self):
        resposta = self.client.get(reverse("health"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/json")
        self.assertEqual(resposta.json()["status"], "ok")
        self.assertEqual(resposta.json()["servico"], "couto-imoveis")


class LoginTests(TestCase):
    def test_login_usa_layout_de_autenticacao(self):
        resposta = self.client.get(reverse("login"))
        self.assertTemplateUsed(resposta, "layouts/base.html")
        self.assertTemplateUsed(resposta, "layouts/auth.html")
        self.assertTemplateUsed(resposta, "pages/login.html")

    def test_formulario_tem_csrf_e_rotulos(self):
        resposta = self.client.get(reverse("login"))
        self.assertContains(resposta, "csrfmiddlewaretoken")
        self.assertContains(resposta, 'for="email"')
        self.assertContains(resposta, 'for="senha"')
        self.assertContains(resposta, 'autocomplete="current-password"')
        self.assertContains(resposta, 'aria-label="Mostrar senha"')
        self.assertContains(resposta, "Não há cadastro público")

    def test_post_invalido_mostra_erro_generico(self):
        resposta = self.client.post(
            reverse("login"), {"email": "alguem@demo.couto", "senha": "errada"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Usuário ou senha inválidos.")
        # Não revela se o e-mail existe (§6.5.3.1)
        self.assertNotContains(resposta, "não encontrado")
        self.assertContains(resposta, 'value="alguem@demo.couto"')

    def test_conta_revogada_tem_aviso_proprio(self):
        resposta = self.client.get(reverse("login"), {"conta": "revogada"})
        self.assertContains(resposta, "Seu acesso foi revogado")


class TelasAppTests(DominioTestMixin, TestCase):
    """Telas operacionais do Gestor; as demais ficam em ``test_rbac``."""

    TELAS = [
        ("painel", {}),
        ("cadastros", {}),
        ("cadastros", {"tipo": "imovel"}),
        ("cadastros", {"tipo": "locador"}),
        ("contrato_novo", {}),
        ("contrato_novo", {"etapa": "1"}),
        ("contrato_novo", {"etapa": "2"}),
        ("contrato_novo", {"etapa": "3"}),
        ("contrato_novo", {"etapa": "4"}),
        ("consultas", {}),
        ("consultas", {"contrato": "CTR-00012"}),
        ("consultas", {"contrato": "CTR-00012", "aba": "historico"}),
    ]

    def setUp(self):
        self.client.force_login(self.gestor)

    def test_telas_respondem_200(self):
        for nome, params in self.TELAS:
            with self.subTest(tela=nome, params=params):
                resposta = self.client.get(reverse(nome), params)
                self.assertEqual(resposta.status_code, 200)

    def test_painel_usa_layout_do_app(self):
        resposta = self.client.get(reverse("painel"))
        self.assertTemplateUsed(resposta, "layouts/app.html")
        self.assertTemplateUsed(resposta, "partials/sidebar.html")
        self.assertTemplateUsed(resposta, "partials/navbar.html")

    def test_painel_mostra_contratos_do_banco(self):
        resposta = self.client.get(reverse("painel"))
        self.assertContains(resposta, "CTR-00012")
        self.assertEqual(resposta.context["resumo"][0]["valor"], 1)

    def _avancar_ate_a_etapa_4(self):
        self.client.post(
            reverse("contrato_novo"),
            {"acao": "selecionar_imovel", "imovel": self.imovel.pk},
        )
        self.client.post(
            reverse("contrato_novo"),
            {"acao": "adicionar_locador", "pessoa": self.joao.pk},
        )
        self.client.post(reverse("contrato_novo"), {"acao": "avancar"})
        self.client.post(
            reverse("contrato_novo"),
            {"acao": "adicionar_inquilino", "pessoa": self.maria.pk},
        )
        self.client.post(reverse("contrato_novo"), {"acao": "avancar"})

    def test_etapa_invalida_nao_pula_etapas(self):
        resposta = self.client.get(reverse("contrato_novo"), {"etapa": "99"})
        self.assertEqual(resposta.context["etapa"], 1)
        resposta = self.client.get(reverse("contrato_novo"), {"etapa": "abc"})
        self.assertEqual(resposta.context["etapa"], 1)

    def test_cadastros_salvar_redireciona_com_mensagem(self):
        resposta = self.client.post(
            reverse("cadastros"),
            {
                "tipo": "inquilino",
                "nome": "Carlos Nunes",
                "cpf": "555.666.777-20",
                "contato": "(84) 95555-4444",
                "endereco": "R. Potiguar, 45, Natal/RN",
            },
        )
        self.assertRedirects(
            resposta,
            f"{reverse('cadastros')}?tipo=inquilino&salvo=1",
            fetch_redirect_response=False,
        )
        self.assertTrue(
            Inquilino.objects.filter(cpf="555.666.777-20").exists()
        )

    def test_cadastros_tipo_desconhecido_cai_em_inquilino(self):
        resposta = self.client.get(reverse("cadastros"), {"tipo": "castelo"})
        self.assertEqual(resposta.context["tipo"], "inquilino")

    def test_cadastros_edicao_preenche_os_campos(self):
        resposta = self.client.get(
            reverse("cadastros"), {"tipo": "inquilino", "editar": self.maria.pk}
        )
        self.assertTrue(resposta.context["editando"])
        self.assertEqual(
            resposta.context["form"]["nome"].value(), "Maria Silva"
        )
        self.assertContains(resposta, "não altera")

    def test_cada_etapa_renderiza_o_proprio_passo(self):
        self._avancar_ate_a_etapa_4()
        esperado = {
            1: "Selecione o imóvel",
            2: "Adicionar locador",
            3: "Adicionar inquilino",
            4: "Vigência e condições",
        }
        for etapa, texto in esperado.items():
            with self.subTest(etapa=etapa):
                resposta = self.client.get(
                    reverse("contrato_novo"), {"etapa": str(etapa)}
                )
                self.assertContains(resposta, texto)
                self.assertEqual(resposta.context["etapa"], etapa)

    def test_stepper_marca_a_etapa_atual(self):
        self._avancar_ate_a_etapa_4()
        resposta = self.client.get(reverse("contrato_novo"), {"etapa": "3"})
        self.assertContains(resposta, 'aria-current="step"')

    def test_resultado_traz_arquivo_e_aviso_de_imutabilidade(self):
        resposta = self.client.get(
            reverse("contrato_resultado", args=[self.contrato.pk])
        )
        self.assertContains(resposta, "CTR00012_v1.pdf")
        self.assertContains(resposta, "Este contrato é imutável")
        self.assertContains(resposta, "Baixar PDF")

    def test_sem_filtro_lista_os_contratos_reais(self):
        resposta = self.client.get(reverse("consultas"))
        self.assertEqual(resposta.context["total"], 2)
        self.assertContains(resposta, "CTR-00012")
        self.assertContains(resposta, "CTR-00010")

    def test_filtro_por_status(self):
        resposta = self.client.get(reverse("consultas"), {"status": "vencido"})
        self.assertEqual(resposta.context["total"], 1)
        self.assertEqual(resposta.context["contratos"][0]["numero"], "CTR-00010")

    def test_filtro_por_termo_ignora_caixa(self):
        resposta = self.client.get(reverse("consultas"), {"q": "RIO BRANCO"})
        self.assertEqual(resposta.context["total"], 1)
        self.assertEqual(resposta.context["contratos"][0]["numero"], "CTR-00010")

    def test_contrato_inexistente_nao_abre_detalhe(self):
        resposta = self.client.get(reverse("consultas"), {"contrato": "CTR-99999"})
        self.assertIsNone(resposta.context["detalhe"])

    def test_detalhe_exibe_partes_e_documento(self):
        resposta = self.client.get(reverse("consultas"), {"contrato": "CTR-00012"})
        self.assertIsNotNone(resposta.context["detalhe"])
        self.assertContains(resposta, "João Costa")
        self.assertContains(resposta, "CTR00012_v1.pdf")

    def test_aba_historico_lista_eventos(self):
        resposta = self.client.get(
            reverse("consultas"), {"contrato": "CTR-00012", "aba": "historico"}
        )
        self.assertEqual(resposta.context["aba"], "historico")
        self.assertTrue(resposta.context["historico"])
        self.assertContains(resposta, "CONTRATO_GERADO")


class AreaInquilinoTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.inquilino_user)

    def test_mostra_apenas_o_contrato_do_vinculo(self):
        resposta = self.client.get(reverse("area_inquilino"))
        numeros = [contrato["numero"] for contrato in resposta.context["contratos"]]
        self.assertEqual(numeros, ["CTR-00012"])
        self.assertContains(resposta, "R. das Acácias")
        self.assertNotContains(resposta, "CTR-00010")


class AdministracaoTests(DominioTestMixin, TestCase):
    def setUp(self):
        self.client.force_login(self.suporte)

    def test_aba_desconhecida_cai_em_usuarios(self):
        resposta = self.client.get(reverse("administracao"), {"aba": "hack"})
        self.assertEqual(resposta.context["aba"], "usuarios")

    def test_lista_solicitacoes_pendentes_do_banco(self):
        resposta = self.client.get(reverse("administracao"))
        self.assertEqual(len(resposta.context["solicitacoes"]), 1)
        self.assertContains(resposta, "Maria Silva")

    def test_logs_mostram_eventos_reais(self):
        resposta = self.client.get(reverse("administracao"), {"aba": "logs"})
        self.assertContains(resposta, "CONTRATO_GERADO")

    def test_executar_mostra_confirmacao(self):
        resposta = self.client.get(
            reverse("administracao"), {"aba": "usuarios", "executado": "1"}
        )
        self.assertContains(resposta, "Solicitações pendentes")

    def test_recusa_exige_motivo(self):
        resposta = self.client.get(
            reverse("administracao"), {"aba": "usuarios", "recusada": "1"}
        )
        self.assertContains(resposta, 'id="motivo-recusa"')
        self.assertContains(resposta, "A recusa exige justificativa")


class DocumentacaoTests(DominioTestMixin, TestCase):
    """Documento de requisitos servido dentro do sistema (Administração)."""

    def test_suporte_abre_o_documento_renderizado(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(reverse("documentacao"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Documento de Requisitos")
        self.assertContains(resposta, "documento-requisitos-couto.md")
        self.assertContains(resposta, "<table>")

    def test_aba_documentacao_aponta_para_o_documento(self):
        self.client.force_login(self.suporte)
        resposta = self.client.get(reverse("administracao"), {"aba": "documentacao"})
        self.assertContains(resposta, reverse("documentacao"))
        self.assertContains(resposta, "docs/documento-requisitos-couto.md")
