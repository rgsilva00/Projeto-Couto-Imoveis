"""Testes da aplicação ``core``.

Na Etapa 1 a suíte cobre três frentes:

* as telas respondem e usam o layout certo (``test_paginas.py``);
* o menu respeita o perfil simulado e os estados de erro aparecem
  (``test_navegacao.py``);
* a interface segue as decisões de §6.5 — sem CDN, foco visível, paleta e
  medidas em token (``test_interface.py``).

Quando os models entrarem (Etapa 2), estes testes viram a rede de segurança
para a migração das telas estáticas para o ORM.
"""
