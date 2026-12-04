/* Couto Imóveis — comportamentos de interface (sem dependência de framework). */
(function () {
  "use strict";

  /* Revelar/ocultar senha (§6.5.3.1) */
  document.querySelectorAll("[data-toggle-password]").forEach(function (botao) {
    var alvo = document.querySelector(botao.getAttribute("data-toggle-password"));
    if (!alvo) return;
    var icone = botao.querySelector("i");

    botao.addEventListener("click", function () {
      var visivel = alvo.getAttribute("type") === "text";
      alvo.setAttribute("type", visivel ? "password" : "text");
      botao.setAttribute("aria-pressed", String(!visivel));
      botao.setAttribute(
        "aria-label",
        visivel ? "Mostrar senha" : "Ocultar senha"
      );
      if (icone) {
        icone.classList.toggle("bi-eye", visivel);
        icone.classList.toggle("bi-eye-slash", !visivel);
      }
      alvo.focus();
    });
  });

  /* Evitar duplo envio e sinalizar carregamento (§6.5.3.1, §6.5.6.4) */
  document.querySelectorAll("form[data-submit-once]").forEach(function (form) {
    form.addEventListener("submit", function (evento) {
      if (!form.checkValidity()) return;
      var botao = evento.submitter || form.querySelector("[type='submit']");
      if (!botao) return;

      /* O botão desabilitado sai do POST; preserva name/value em hidden. */
      if (botao.name) {
        var oculto = document.createElement("input");
        oculto.type = "hidden";
        oculto.name = botao.name;
        oculto.value = botao.value;
        form.appendChild(oculto);
      }

      botao.disabled = true;
      botao.setAttribute("aria-busy", "true");
      var rotulo = botao.getAttribute("data-loading-label");
      if (rotulo) {
        botao.dataset.rotuloOriginal = botao.textContent;
        botao.textContent = rotulo;
      }
    });
  });

  /* Busca local nas listas de cadastros do Novo Contrato (§6.5.6.3) */
  function normalizarTexto(valor) {
    return String(valor || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();
  }

  document.querySelectorAll("[data-filtro-lista]").forEach(function (campo) {
    var lista = document.getElementById(campo.getAttribute("data-filtro-lista"));
    if (!lista) return;
    var vazio = lista.parentElement.querySelector("[data-sem-resultado]");

    campo.addEventListener("input", function () {
      var termo = normalizarTexto(campo.value.trim());
      var visiveis = 0;
      lista.querySelectorAll("[data-busca]").forEach(function (item) {
        var combina =
          !termo ||
          normalizarTexto(item.getAttribute("data-busca")).indexOf(termo) !== -1;
        item.hidden = !combina;
        if (combina) visiveis += 1;
      });
      if (vazio) vazio.hidden = visiveis > 0 || !termo;
    });
  });

  /* Resumo do contrato acompanha a digitação da vigência (§6.5.6.4) */
  var espelho = [
    ["#vigencia-inicio", "inicio"],
    ["#vigencia-fim", "fim"],
    ["#valor", "valor"],
  ];
  espelho.forEach(function (par) {
    var campo = document.querySelector(par[0]);
    var alvo = document.querySelector('[data-resumo="' + par[1] + '"]');
    if (!campo || !alvo) return;
    campo.addEventListener("input", function () {
      alvo.textContent = campo.value.trim() || "—";
    });
  });

  /* O campo de busca do passo abre o seletor e leva o foco para a modal */
  document.querySelectorAll("[data-abre-modal]").forEach(function (campo) {
    var modalEl = document.getElementById(campo.getAttribute("data-abre-modal"));
    if (!modalEl || !window.bootstrap) return;
    var alvo = document.getElementById(campo.getAttribute("data-espelha"));

    campo.addEventListener("click", function () {
      window.bootstrap.Modal.getOrCreateInstance(modalEl).show();
    });
    /* O foco automático do Bootstrap para no botão de fechar; depois que a
       armadilha de foco se assenta, levamos o cursor para a busca. */
    modalEl.addEventListener("shown.bs.modal", function () {
      if (!alvo) return;
      window.requestAnimationFrame(function () {
        alvo.focus();
      });
    });
  });

  /* Solicitação de acesso: campos condicionais (CU-02, parte 1) */
  var formAcesso = document.querySelector("[data-form-acesso]");
  if (formAcesso) {
    var campoAlvo = formAcesso.querySelector("#id_alvo");
    var campoAcao = formAcesso.querySelector("#id_acao");
    var campoPerfil = formAcesso.querySelector("#id_perfil_solicitado");
    var blocoNovo = formAcesso.querySelector("[data-campo-novo]");
    var blocoPrazo = formAcesso.querySelector("[data-campo-prazo]");
    var blocoInquilino = formAcesso.querySelector("[data-campo-inquilino]");

    var atualizarAcesso = function () {
      var novo = campoAlvo && !campoAlvo.value;
      var conceder = campoAcao && campoAcao.value === "CONCEDER";
      if (blocoNovo) blocoNovo.hidden = !novo;
      if (blocoPrazo) {
        blocoPrazo.hidden = !(conceder && campoPerfil.value === "OPERACIONAL");
      }
      if (blocoInquilino) {
        blocoInquilino.hidden = !(conceder && campoPerfil.value === "INQUILINO");
      }
    };

    [campoAlvo, campoAcao, campoPerfil].forEach(function (campo) {
      if (campo) campo.addEventListener("change", atualizarAcesso);
    });
    atualizarAcesso();
  }

  /* Administração: só habilita Executar/Recusar com uma linha selecionada */
  var formPendentes = document.getElementById("form-executar");
  if (formPendentes) {
    var botoesPendentes = document.querySelectorAll("[data-acao-pendente]");
    var radiosPendentes = formPendentes.querySelectorAll(
      'input[name="solicitacao"]'
    );

    var atualizarPendentes = function () {
      var marcado = formPendentes.querySelector(
        'input[name="solicitacao"]:checked'
      );
      botoesPendentes.forEach(function (botao) {
        botao.disabled = !marcado;
      });
      var oculto = document.getElementById("recusar-solicitacao");
      if (oculto) oculto.value = marcado ? marcado.value : "";
    };

    radiosPendentes.forEach(function (radio) {
      radio.addEventListener("change", atualizarPendentes);
    });
    atualizarPendentes();
  }

  /* Ações destrutivas ou que criam versão pedem confirmação explícita */
  document.querySelectorAll("form[data-confirmar]").forEach(function (form) {
    form.addEventListener("submit", function (evento) {
      if (!window.confirm(form.getAttribute("data-confirmar"))) {
        evento.preventDefault();
      }
    });
  });

  /* PWA: registra o service worker (só funciona em https ou localhost) */
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", function () {
      navigator.serviceWorker
        .register("/sw.js", { scope: "/" })
        .catch(function () {
          /* sem PWA o sistema continua funcionando normalmente */
        });
    });
  }

  /* Faixas de sucesso temporárias (§6.5.5.2) */
  document.querySelectorAll("[data-auto-dismiss]").forEach(function (faixa) {
    window.setTimeout(function () {
      faixa.classList.remove("show");
      faixa.classList.add("fade");
      window.setTimeout(function () {
        faixa.remove();
      }, 200);
    }, Number(faixa.getAttribute("data-auto-dismiss")) || 4000);
  });

  /* Arquivar: a mesma modal serve a lista e o formulário de edição (RN10) */
  document.querySelectorAll("#modal-arquivar").forEach(function (modal) {
    modal.addEventListener("show.bs.modal", function (evento) {
      var gatilho = evento.relatedTarget;
      if (!gatilho) return;

      var campoPk = modal.querySelector("input[name='pk']");
      if (campoPk) campoPk.value = gatilho.getAttribute("data-pk") || "";

      var nome = modal.querySelector("[data-nome-registro]");
      if (nome) {
        nome.textContent = gatilho.getAttribute("data-nome") || "este cadastro";
      }
    });
  });

  /* CPF/CNPJ: aviso no blur, sem esperar o submit (EU-01, §6.5.5.1).
     O servidor continua sendo a autoridade; aqui é só o retorno imediato. */
  function digitos(valor) {
    return String(valor || "").replace(/\D/g, "");
  }

  function repetidos(digitosLimpos) {
    return /^(\d)\1+$/.test(digitosLimpos);
  }

  function digitoVerificador(base, pesos) {
    var soma = 0;
    for (var i = 0; i < base.length; i += 1) {
      soma += Number(base.charAt(i)) * pesos[i];
    }
    var resto = soma % 11;
    return resto < 2 ? "0" : String(11 - resto);
  }

  function cpfValido(valor) {
    var d = digitos(valor);
    if (d.length !== 11 || repetidos(d)) return false;
    var pesos1 = [10, 9, 8, 7, 6, 5, 4, 3, 2];
    var pesos2 = [11, 10, 9, 8, 7, 6, 5, 4, 3, 2];
    return (
      d.slice(9) ===
      digitoVerificador(d.slice(0, 9), pesos1) +
        digitoVerificador(d.slice(0, 10), pesos2)
    );
  }

  function cnpjValido(valor) {
    var d = digitos(valor);
    if (d.length !== 14 || repetidos(d)) return false;
    var pesos1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    var pesos2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
    return (
      d.slice(12) ===
      digitoVerificador(d.slice(0, 12), pesos1) +
        digitoVerificador(d.slice(0, 13), pesos2)
    );
  }

  function avisoDocumento(campo, texto) {
    var id = "aviso-" + (campo.name || "documento");
    var aviso = document.getElementById(id);
    if (!aviso) {
      aviso = document.createElement("p");
      aviso.id = id;
      aviso.className = "field-error";
      campo.insertAdjacentElement("afterend", aviso);
    }
    aviso.innerHTML =
      '<i class="bi bi-exclamation-circle-fill" aria-hidden="true"></i><span></span>';
    aviso.querySelector("span").textContent = texto;
    campo.classList.add("is-invalid");
    campo.setAttribute("aria-invalid", "true");

    var descrito = (campo.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter(Boolean);
    if (descrito.indexOf(id) === -1) {
      descrito.push(id);
      campo.setAttribute("aria-describedby", descrito.join(" "));
    }
  }

  function limparAvisoDocumento(campo) {
    var id = "aviso-" + (campo.name || "documento");
    var aviso = document.getElementById(id);
    if (aviso) aviso.remove();

    var descrito = (campo.getAttribute("aria-describedby") || "")
      .split(/\s+/)
      .filter(function (item) {
        return item && item !== id;
      });
    if (descrito.length) {
      campo.setAttribute("aria-describedby", descrito.join(" "));
    } else {
      campo.removeAttribute("aria-describedby");
    }

    /* Não apagar o estado de erro que o servidor renderizou. */
    if (!document.getElementById("erro-" + campo.name)) {
      campo.classList.remove("is-invalid");
      campo.removeAttribute("aria-invalid");
    }
  }

  document.querySelectorAll("[data-valida-documento]").forEach(function (campo) {
    campo.addEventListener("blur", function () {
      /* Se o servidor já explicou o erro, não repetir a mensagem. */
      if (document.getElementById("erro-" + campo.name)) return;

      var valor = campo.value.trim();
      if (!valor) {
        limparAvisoDocumento(campo);
        return;
      }
      var tipo = campo.getAttribute("data-valida-documento");
      var valido = tipo === "cpf" ? cpfValido(valor) : cpfValido(valor) || cnpjValido(valor);
      if (valido) {
        limparAvisoDocumento(campo);
        return;
      }
      avisoDocumento(
        campo,
        tipo === "cpf"
          ? "CPF inválido. Confira os 11 dígitos e o dígito verificador."
          : "CPF ou CNPJ inválido. Confira os dígitos verificadores."
      );
    });

    campo.addEventListener("input", function () {
      limparAvisoDocumento(campo);
    });

    if (campo.form) {
      campo.form.addEventListener("submit", function () {
        limparAvisoDocumento(campo);
      });
    }
  });
})();
