"""CPF/CNPJ: dígito verificador, formatação e unicidade (EU-01)."""

from __future__ import annotations

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase, TestCase

from core.models import Imovel, Inquilino, Locador
from core.validators import (
    apenas_digitos,
    cnpj_valido,
    cpf_valido,
    documento_valido,
    formatar_cnpj,
    formatar_cpf,
    normalizar_documento,
    validar_cnpj,
    validar_cpf,
    validar_documento,
)


class FuncoesDeDocumentoTests(SimpleTestCase):
    def test_cpf_aceita_formatado_e_somente_digitos(self):
        for valor in ("123.456.789-09", "12345678909", " 123 456 789 09 "):
            with self.subTest(valor=valor):
                self.assertTrue(cpf_valido(valor))

    def test_cpf_conhecidos_validos(self):
        for valor in ("987.654.321-00", "111.444.777-35", "529.982.247-25"):
            with self.subTest(valor=valor):
                self.assertTrue(cpf_valido(valor))

    def test_cpf_rejeita_digito_errado(self):
        # O CPF fictício antigo do seed: primeiro dígito correto, segundo não.
        self.assertFalse(cpf_valido("123.456.789-00"))

    def test_cpf_rejeita_digitos_repetidos(self):
        for valor in (
            "111.111.111-11",
            "000.000.000-00",
            "999.999.999-99",
        ):
            with self.subTest(valor=valor):
                self.assertFalse(cpf_valido(valor))

    def test_cpf_rejeita_tamanho_ou_vazio(self):
        for valor in ("", None, "123", "123.456.789-090", "abcdefghijk"):
            with self.subTest(valor=valor):
                self.assertFalse(cpf_valido(valor))

    def test_cnpj_aceita_formatado_e_somente_digitos(self):
        for valor in ("11.222.333/0001-81", "11222333000181"):
            with self.subTest(valor=valor):
                self.assertTrue(cnpj_valido(valor))

    def test_cnpj_rejeita_digito_errado_e_repetidos(self):
        for valor in ("11.222.333/0001-80", "11.111.111/1111-11", "123"):
            with self.subTest(valor=valor):
                self.assertFalse(cnpj_valido(valor))

    def test_documento_aceita_cpf_ou_cnpj(self):
        self.assertTrue(documento_valido("123.456.789-09"))
        self.assertTrue(documento_valido("11.222.333/0001-81"))
        self.assertFalse(documento_valido("123.456.789-00"))

    def test_normalizar_formata_os_dois_tipos(self):
        self.assertEqual(normalizar_documento("12345678909"), "123.456.789-09")
        self.assertEqual(
            normalizar_documento("11222333000181"), "11.222.333/0001-81"
        )
        self.assertEqual(normalizar_documento("  abc  "), "abc")

    def test_formatadores_preservam_texto_invalido(self):
        self.assertEqual(formatar_cpf("123"), "123")
        self.assertEqual(formatar_cnpj("123"), "123")

    def test_apenas_digitos_remove_mascara(self):
        self.assertEqual(apenas_digitos("11.222.333/0001-81"), "11222333000181")

    def test_validadores_levantam_erro_com_codigo(self):
        with self.assertRaises(ValidationError) as cpf:
            validar_cpf("123.456.789-00")
        self.assertEqual(cpf.exception.code, "cpf_invalido")

        with self.assertRaises(ValidationError) as cnpj:
            validar_cnpj("11.222.333/0001-80")
        self.assertEqual(cnpj.exception.code, "cnpj_invalido")

        with self.assertRaises(ValidationError) as documento:
            validar_documento("000.000.000-00")
        self.assertEqual(documento.exception.code, "documento_invalido")


class ValidacaoNoModeloTests(TestCase):
    def _inquilino(self, cpf: str, **extra) -> Inquilino:
        dados = {
            "nome": "Pessoa de Teste",
            "cpf": cpf,
            "endereco": "R. de Teste, 1",
            "contato": "(84) 90000-0000",
        }
        dados.update(extra)
        return Inquilino(**dados)

    def test_inquilino_com_cpf_invalido_falha_no_full_clean(self):
        with self.assertRaises(ValidationError) as contexto:
            self._inquilino("123.456.789-00").full_clean()
        self.assertIn("cpf", contexto.exception.message_dict)

    def test_inquilino_guarda_cpf_no_formato_canonico(self):
        pessoa = self._inquilino("12345678909")
        pessoa.full_clean()
        self.assertEqual(pessoa.cpf, "123.456.789-09")

    def test_locador_aceita_cpf_e_cnpj(self):
        for documento in ("123.456.789-09", "11.222.333/0001-81"):
            with self.subTest(documento=documento):
                locador = Locador(
                    nome="Locador de Teste",
                    cpf_cnpj=documento,
                    endereco="Av. de Teste, 2",
                    contato="(84) 91111-1111",
                )
                locador.full_clean()
                self.assertEqual(locador.cpf_cnpj, documento)

    def test_locador_com_documento_invalido_falha(self):
        locador = Locador(
            nome="Locador de Teste",
            cpf_cnpj="11.222.333/0001-80",
            endereco="Av. de Teste, 2",
        )
        with self.assertRaises(ValidationError) as contexto:
            locador.full_clean()
        self.assertIn("cpf_cnpj", contexto.exception.message_dict)

    def test_documento_ativo_duplicado_falha(self):
        Inquilino.objects.create(
            nome="Maria",
            cpf="123.456.789-09",
            endereco="R. A",
            contato="(84) 90000-0000",
        )
        with self.assertRaises(ValidationError) as contexto:
            self._inquilino("12345678909").full_clean()
        self.assertIn("cpf", contexto.exception.message_dict)

    def test_documento_arquivado_continua_bloqueando(self):
        arquivada = Inquilino.objects.create(
            nome="Maria",
            cpf="123.456.789-09",
            endereco="R. A",
            contato="(84) 90000-0000",
        )
        arquivada.delete()

        with self.assertRaises(ValidationError) as contexto:
            self._inquilino("123.456.789-09").full_clean()
        mensagem = " ".join(contexto.exception.message_dict["cpf"])
        self.assertIn("arquivado", mensagem)

    def test_matricula_arquivada_continua_bloqueando(self):
        imovel = Imovel.objects.create(
            endereco="R. A, 1",
            matricula="MAT-ARQUIVADA",
        )
        imovel.delete()

        novo = Imovel(endereco="R. B, 2", matricula="MAT-ARQUIVADA")
        with self.assertRaises(ValidationError) as contexto:
            novo.full_clean()
        self.assertIn("matricula", contexto.exception.message_dict)
