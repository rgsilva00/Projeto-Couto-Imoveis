{% load static %}
/* Service worker do Couto Imóveis — cache só de estáticos e da página offline. */
const CACHE = "couto-{{ versao }}";
const OFFLINE = "{% url 'offline' %}";
const PRECACHE = [
  OFFLINE,
  "{% static 'css/couto.css' %}",
  "{% static 'img/logo-couto.svg' %}",
  "{% static 'img/icons/icon-192.png' %}",
  "{% static 'img/icons/icon-512.png' %}",
];

self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches
      .open(CACHE)
      .then((cache) => cache.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((chaves) =>
        Promise.all(chaves.filter((c) => c !== CACHE).map((c) => caches.delete(c)))
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (evento) => {
  const requisicao = evento.request;
  if (requisicao.method !== "GET") return;

  const url = new URL(requisicao.url);
  if (url.origin !== self.location.origin) return;

  /* Navegação: rede primeiro; sem rede, a página offline. */
  if (requisicao.mode === "navigate") {
    evento.respondWith(
      fetch(requisicao).catch(() => caches.match(OFFLINE))
    );
    return;
  }

  /* Estáticos: cache primeiro, atualizando em segundo plano. */
  if (url.pathname.startsWith("/static/")) {
    evento.respondWith(
      caches.match(requisicao).then((hit) => {
        if (hit) return hit;
        return fetch(requisicao).then((resposta) => {
          if (resposta.ok && resposta.type === "basic") {
            const copia = resposta.clone();
            caches.open(CACHE).then((cache) => cache.put(requisicao, copia));
          }
          return resposta;
        });
      })
    );
  }
});
