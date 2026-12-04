"""PWA: manifest, service worker, offline e ganchos no HTML."""

from __future__ import annotations

import json

from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse


class PwaTests(TestCase):
    def test_manifest_valido(self):
        resposta = self.client.get(reverse("manifest"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/manifest+json")
        dados = json.loads(resposta.content)
        self.assertEqual(dados["short_name"], "Couto")
        self.assertEqual(dados["start_url"], "/")
        self.assertEqual(dados["scope"], "/")
        self.assertEqual(dados["display"], "standalone")
        self.assertEqual(len(dados["icons"]), 3)
        self.assertTrue(any(i["purpose"] == "maskable" for i in dados["icons"]))

    def test_service_worker_na_raiz_e_sem_cache(self):
        resposta = self.client.get(reverse("service_worker"))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/javascript")
        self.assertEqual(resposta["Service-Worker-Allowed"], "/")
        self.assertIn("no-cache", resposta["Cache-Control"])
        corpo = resposta.content.decode()
        self.assertIn("addEventListener(\"install\"", corpo)
        self.assertIn("/offline/", corpo)

    def test_offline_e_publica(self):
        resposta = self.client.get(reverse("offline"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Sem conexão")
        self.assertContains(resposta, "Tentar novamente")

    def test_head_liga_manifest_e_icone(self):
        resposta = self.client.get(reverse("login"))
        self.assertContains(resposta, reverse("manifest"))
        self.assertContains(resposta, "apple-touch-icon")
        self.assertContains(resposta, 'name="theme-color"')

    def test_icones_existem_no_static(self):
        for nome in (
            "img/icons/icon-192.png",
            "img/icons/icon-512.png",
            "img/icons/maskable-512.png",
        ):
            with self.subTest(icone=nome):
                self.assertIsNotNone(finders.find(nome))

    def test_js_registra_o_service_worker(self):
        with open("static/js/couto.js", encoding="utf-8") as arquivo:
            self.assertIn('register("/sw.js"', arquivo.read())
