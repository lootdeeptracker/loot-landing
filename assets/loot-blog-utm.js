/*
 * loot-blog-utm.js · a utm do blog (3.10.16; a aba Blog do /admin liga a leitura do post ao cadastro).
 * Nas páginas do blog (o post, o ler.html?p=<slug> e a lista), todo link para o app (Criar minha conta, Cadastre-se, Já tenho conta,
 * Entrar) leva:
 *   utm_source=blog, utm_campaign=<slug do post> (cortado em 40, como a rota corta; na lista, "blog") e
 *   utm_medium = a origem do leitor, feita aqui no navegador: 'utm.<fonte>' se a página chegou com utm_source (a utm vale antes do
 *   referrer, a régua da aba), 'landing' se veio do próprio site, o domínio do document.referrer (www.google.com) ou 'direto'.
 * Só o domínio sai do navegador: o caminho e a busca do site anterior, nunca. Sem cookie e sem armazenamento. Do Not Track ou Global
 * Privacy Control ligado: nada é repassado (como no loot-site.js). Carrega DEPOIS do loot-site.js (defer, na ordem): ele prepara os
 * links e este fecha a utm do blog, na carga e a cada conteúdo novo (o evento loot:conteudo do loot-blog.js). Falha é silenciosa.
 */
(function () {
  'use strict';

  var APP = 'app.lootdeep.com';
  var PROPRIO_SITE = ['www.lootdeep.com', 'lootdeep.com'];
  var SLUG = /^[a-z0-9][a-z0-9-]{2,80}$/;
  var nav = window.navigator || {};
  var privado = nav.doNotTrack === '1' || nav.doNotTrack === 'yes' || window.doNotTrack === '1' ||
    nav.msDoNotTrack === '1' || nav.globalPrivacyControl === true;

  // a mesma limpeza da utm no app (lib/telemetria/origem.ts): minúsculas, [a-z0-9._-], até 40
  function utmLimpa(v) {
    v = String(v == null ? '' : v).replace(/^\s+|\s+$/g, '').toLowerCase().replace(/[^a-z0-9._-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
    return v || null;
  }

  // lida uma vez, antes de o loot-site.js limpar a barra de endereço
  var fonteDaVisita = null, pedido = null;
  try {
    var busca = new URLSearchParams(window.location.search);
    fonteDaVisita = utmLimpa(busca.get('utm_source'));
    pedido = busca.get('p');
  } catch (e) {}

  function origemDoLeitor() {
    if (fonteDaVisita) return utmLimpa('utm.' + fonteDaVisita);
    try {
      if (!document.referrer) return 'direto';
      var u = new URL(document.referrer);
      var host = u.hostname.toLowerCase();
      if (u.origin === window.location.origin || PROPRIO_SITE.indexOf(host) >= 0) return 'landing';
      return utmLimpa(host) || 'direto';
    } catch (e) { return 'direto'; }
  }

  // a campanha: o slug do post (o gerado tem data-slug; o ler.html, o ?p=), ou "blog" na lista
  function campanha() {
    var raiz = document.querySelector('[data-blog]');
    if (!raiz) return null;
    var tipo = raiz.getAttribute('data-blog');
    var slug = tipo === 'post' ? raiz.getAttribute('data-slug') : tipo === 'ler' ? pedido : null;
    if (tipo !== 'lista' && !SLUG.test(slug || '')) return null;
    return (tipo === 'lista' ? 'blog' : slug).slice(0, 40);
  }

  var meio = origemDoLeitor();

  function fechar() {
    if (privado) return;
    try {
      var camp = campanha();
      if (!camp) return;
      var links = document.querySelectorAll('a[href]');
      for (var i = 0; i < links.length; i++) {
        var u = new URL(links[i].getAttribute('href'), window.location.href);
        if (u.protocol !== 'https:' || u.hostname.toLowerCase() !== APP) continue;
        u.searchParams.set('utm_source', 'blog');
        u.searchParams.set('utm_medium', meio);
        u.searchParams.set('utm_campaign', camp);
        links[i].setAttribute('href', u.toString());
      }
    } catch (e) {}
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fechar);
  else fechar();
  document.addEventListener('loot:conteudo', fechar);
})();
