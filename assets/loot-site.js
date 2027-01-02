/*
 * loot-site.js · o script do site (www.lootdeep.com), em todas as páginas e idiomas.
 * Faz quatro coisas, sem biblioteca:
 *   1. o botão "Solicitar acesso" leva ao cadastro do Loot Player repassando utm_source, utm_medium e utm_campaign da visita, e os
 *      links do PRÓPRIO site levam a utm junto (só no endereço: sem cookie e sem armazenamento), para o botão da 2ª página ainda
 *      saber de onde a pessoa veio (25/12/2026: abrir o Loot Teams ou trocar o idioma perdia a utm, e o pedido chegava sem origem);
 *      O link com utm própria (data-utm, o Solicitar acesso do blog) leva a dele quando a visita não trouxe nenhuma (3.10.6);
 *   2. manda ao tracker do Loot (aba "Landing" do /admin) os eventos da visita: sem cookie, sem localStorage, sem identificador; a
 *      visita da página aberta por DENTRO do site vai sem a utm (a chegada pela campanha conta uma vez). 3.10.16 (founder 29/12: o
 *      que só o Vercel Analytics media vem também para o tracker): engajado (15 s com a aba à vista ou 50% rolados), o tempo na página
 *      (os segundos com a aba à vista, mandados quando ela some ou fecha), o clique em Entrar, a aba do tour do Player e a tela do
 *      simulador do Loot Teams (uma vez por aba ou tela em cada página);
 *   3. tira utm/fbclid da barra de endereço depois de lidos;
 *   4. o aviso de cookies e o Meta Pixel: o fbevents.js da Meta só carrega DEPOIS do aceite. A escolha fica no localStorage
 *      ('loot_cookies' = 'sim' | 'nao'), o único dado de consentimento que o site guarda. Recusar = nada da Meta carrega.
 * Do Not Track ou Global Privacy Control ligado: não envia nada ao tracker, não repassa utm, o aviso nem aparece e a Meta não carrega.
 * Qualquer falha é silenciosa.
 */
(function () {
  'use strict';

  // ===== CONTRATO COM O TRACKER: o único lugar com endereço, nomes de campo e nomes de evento =====
  var CONTRATO = {
    endereco: 'https://app.lootdeep.com/api/telemetry/landing',
    tetoDoCorpo: 2000,
    campos: {
      pagina: 'pagina',
      idioma: 'idioma',
      ref: 'ref',
      utmSource: 'utm_source',
      utmMedium: 'utm_medium',
      utmCampaign: 'utm_campaign',
      evento: 'evento',
      // 3.10.16: a aba do tour ou a tela do simulador (texto curto, [a-z0-9_-]) e os segundos à vista do tempo_na_pagina
      detalhe: 'detalhe',
      segundos: 'segundos'
    },
    eventos: {
      visita: 'visita',
      solicitarAcesso: 'clique_solicitar_acesso',
      lootTeams: 'clique_loot_teams',
      rolagem50: 'rolagem_50',
      rolagem90: 'rolagem_90',
      // 3.10.16
      engajado: 'engajado',
      tempoNaPagina: 'tempo_na_pagina',
      entrar: 'clique_entrar',
      tourPlayer: 'tour_player',
      visaoProduto: 'visao_produto'
    },
    // engajado: este tempo com a aba à vista (ou a rolagem de 50%)
    engajadoMs: 15000,
    // o teto dos segundos de um envio do tempo na página (uma aba esquecida aberta não vira horas)
    tetoDeSegundos: 1800
  };
  // os endereços do PRÓPRIO site (com e sem www): link para eles leva a utm; visita que veio deles não é chegada nova
  var PROPRIO_SITE = ['www.lootdeep.com', 'lootdeep.com'];
  // o cadastro do Loot Player no app (com a porta limitada, a mesma página vira o pedido de acesso)
  var CADASTRO_DO_PLAYER = 'https://app.lootdeep.com/player-signup';
  // o Entrar (login do app): o clique vai ao tracker (3.10.16)
  var ENTRAR = /^https:\/\/app\.lootdeep\.com\/login(?:[?#]|$)/;
  // o Meta Pixel (anúncios do Instagram e do Facebook): só com o aceite no aviso de cookies
  var META = {
    pixel: '1348033667338222',
    script: 'https://connect.facebook.net/en_US/fbevents.js',
    chaveDaEscolha: 'loot_cookies'
  };
  // ================================================================================================

  var nav = window.navigator || {};
  var privado = nav.doNotTrack === '1' || nav.doNotTrack === 'yes' || window.doNotTrack === '1' ||
    nav.msDoNotTrack === '1' || nav.globalPrivacyControl === true;

  function limpo(v) {
    if (typeof v !== 'string') return null;
    v = v.replace(/^\s+|\s+$/g, '').slice(0, 200);
    return v ? v : null;
  }

  // lidos uma vez, antes de a barra de endereço ser limpa
  var utm = { source: null, medium: null, campaign: null };
  try {
    var busca = new URLSearchParams(window.location.search);
    utm.source = limpo(busca.get('utm_source'));
    utm.medium = limpo(busca.get('utm_medium'));
    utm.campaign = limpo(busca.get('utm_campaign'));
  } catch (e) {}

  function idioma() {
    var l = String(document.documentElement.getAttribute('lang') || '').toLowerCase().split('-')[0];
    return l === 'en' || l === 'es' || l === 'ru' ? l : 'pt';
  }

  // o ler.html do blog (/blog/ler.html?p=<slug>, /en/blog/ler.html...) leva a busca junto: o app reconhece o post pelo ?p= (3.10.16)
  function pagina() {
    var p = window.location.pathname || '/';
    return /^\/(?:(?:en|es|ru)\/)?blog\/ler(?:\.html)?$/.test(p) ? p + (window.location.search || '') : p;
  }

  // só a origem (esquema e domínio) do site anterior: o caminho e a busca de lá nunca saem do navegador
  function origemDaVisita() {
    try {
      if (!document.referrer) return null;
      return new URL(document.referrer).origin || null;
    } catch (e) { return null; }
  }

  // o endereço é do próprio site? (a página aberta agora, o www ou o domínio sem www; http ou https)
  function doProprioSite(u) {
    if (u.origin === window.location.origin) return true;
    return (u.protocol === 'https:' || u.protocol === 'http:') && PROPRIO_SITE.indexOf(u.hostname.toLowerCase()) >= 0;
  }

  // a visita veio de outra página do próprio site (navegação interna: a utm que veio junto no endereço não é chegada nova)
  function veioDoProprioSite() {
    try { return !!document.referrer && doProprioSite(new URL(document.referrer)); } catch (e) { return false; }
  }

  // o detalhe do evento: só [a-z0-9_-], até 40
  function detalheLimpo(v) {
    v = String(v == null ? '' : v).toLowerCase().replace(/[^a-z0-9_-]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 40);
    return v || null;
  }

  function enviar(evento, extra) {
    if (privado) return;
    try {
      var c = CONTRATO.campos, dados = {};
      // a CHEGADA conta uma vez: a visita de uma página aberta por dentro do site vai sem a utm (a utm viajou no link só para o
      // "Solicitar acesso" de lá saber a origem); os cliques continuam com ela (são de quem chegou pela campanha)
      var semUtm = evento === CONTRATO.eventos.visita && veioDoProprioSite();
      dados[c.pagina] = pagina();
      dados[c.idioma] = idioma();
      dados[c.ref] = origemDaVisita();
      dados[c.utmSource] = semUtm ? null : utm.source;
      dados[c.utmMedium] = semUtm ? null : utm.medium;
      dados[c.utmCampaign] = semUtm ? null : utm.campaign;
      dados[c.evento] = evento;
      if (extra && extra.detalhe) dados[c.detalhe] = extra.detalhe;
      if (extra && typeof extra.segundos === 'number') dados[c.segundos] = extra.segundos;
      var corpo = JSON.stringify(dados);
      if (corpo.length > CONTRATO.tetoDoCorpo) return;
      var foi = false;
      // string no sendBeacon = text/plain: pedido simples, sem preflight de CORS (o servidor lê o corpo como JSON). A resposta não é lida.
      if (nav.sendBeacon) {
        try { foi = nav.sendBeacon(CONTRATO.endereco, corpo); } catch (e) { foi = false; }
      }
      if (!foi && window.fetch) {
        window.fetch(CONTRATO.endereco, {
          method: 'POST', body: corpo, keepalive: true, mode: 'no-cors', credentials: 'omit',
          headers: { 'Content-Type': 'text/plain;charset=UTF-8' }
        })['catch'](function () {});
      }
    } catch (e) {}
  }

  var feitos = {};
  function umaVez(evento) {
    if (feitos[evento]) return;
    feitos[evento] = true;
    enviar(evento);
  }

  // 1. o link do cadastro com a origem da visita
  function linkDoCadastro() {
    try {
      var u = new URL(CADASTRO_DO_PLAYER);
      if (!privado) {
        if (utm.source) u.searchParams.set('utm_source', utm.source);
        if (utm.medium) u.searchParams.set('utm_medium', utm.medium);
        if (utm.campaign) u.searchParams.set('utm_campaign', utm.campaign);
      }
      return u.toString();
    } catch (e) { return CADASTRO_DO_PLAYER; }
  }

  // 1c. o link com a utm PRÓPRIA (data-utm="fonte|meio|campanha": o Solicitar acesso do blog, 3.10.6): sem a utm da visita, ele leva a
  //     dele (o pedido chega com origem "blog"); com a utm da visita, a da visita vale (a 1ª chegada, como em todo o site). Do Not Track
  //     ou Global Privacy Control: nada é repassado, nem a do link.
  function linkComUtmPropria(el) {
    try {
      var p = String(el.getAttribute('data-utm') || '').split('|');
      if (privado || utm.source || !limpo(p[0])) return null;
      var u = new URL(CADASTRO_DO_PLAYER);
      u.searchParams.set('utm_source', limpo(p[0]));
      if (limpo(p[1])) u.searchParams.set('utm_medium', limpo(p[1]));
      if (limpo(p[2])) u.searchParams.set('utm_campaign', limpo(p[2]));
      return u.toString();
    } catch (e) { return null; }
  }

  // 1d. a volta depois do cadastro (data-volta, o blog: 3.10.9): só o caminho do post completo pela porta do app; nada mais passa
  //     (o app confere de novo: lib/services/player/voltaDoCadastro.ts)
  var VOLTA = /^\/api\/public\/blog\/abrir(\/[a-z0-9][a-z0-9-]{2,80})?$/;
  function comVolta(el, href) {
    try {
      var v = String(el.getAttribute('data-volta') || '');
      if (!VOLTA.test(v)) return href;
      var u = new URL(href);
      u.searchParams.set('volta', v);
      return u.toString();
    } catch (e) { return href; }
  }

  function prepararLinks() {
    try {
      var destino = linkDoCadastro();
      var acesso = document.querySelectorAll('[data-acao="solicitar-acesso"]');
      for (var i = 0; i < acesso.length; i++) acesso[i].setAttribute('href', comVolta(acesso[i], linkComUtmPropria(acesso[i]) || destino));
    } catch (e) {}
    levarUtmNosLinks();
  }

  // 1b. a navegação DENTRO do site leva a utm da visita no endereço (o Loot Teams, o idioma, os manuais): a próxima página lê de novo
  //     e o "Solicitar acesso" de lá continua com a origem. Só o próprio site (relativo, www.lootdeep.com ou lootdeep.com); e-mail e
  //     link de fora ficam como estão; link que já tem utm_source não muda. A âncora da PRÓPRIA página (/teams.html#planos dentro da
  //     teams.html) vira só '#planos': rola sem recarregar. Do Not Track ou Global Privacy Control: nada é repassado.
  function caminhoDaPagina(p) {
    // '/en/index.html', '/en/' e '/en' são a mesma página; '/teams.html' e '/teams' também
    return String(p || '/').replace(/\/index\.html$/i, '/').replace(/\.html$/i, '').replace(/(.)\/$/, '$1');
  }

  function levarUtmNosLinks() {
    if (privado || !utm.source) return;
    try {
      var links = document.querySelectorAll('a[href]');
      for (var i = 0; i < links.length; i++) {
        var a = links[i];
        var bruto = a.getAttribute('href') || '';
        if (bruto.charAt(0) === '#' || /^(mailto|tel|javascript):/i.test(bruto)) continue;
        var u = new URL(bruto, window.location.href);
        if (!doProprioSite(u) || u.searchParams.has('utm_source')) continue;
        if (u.hash && !u.search && caminhoDaPagina(u.pathname) === caminhoDaPagina(window.location.pathname)) {
          a.setAttribute('href', u.hash);
          continue;
        }
        u.searchParams.set('utm_source', utm.source);
        if (utm.medium) u.searchParams.set('utm_medium', utm.medium);
        if (utm.campaign) u.searchParams.set('utm_campaign', utm.campaign);
        // o relativo continua relativo; o absoluto (o www ou o sem www) continua absoluto
        var absoluto = /^[a-z][a-z0-9+.-]*:|^\/\//i.test(bruto);
        a.setAttribute('href', absoluto ? u.href : u.pathname + u.search + u.hash);
      }
    } catch (e) {}
  }

  // 2. os cliques (um envio por clique; a visita e a rolagem, uma vez por página)
  document.addEventListener('click', function (ev) {
    try {
      var el = ev.target && ev.target.closest ? ev.target.closest('[data-acao]') : null;
      if (!el) return;
      var acao = el.getAttribute('data-acao');
      if (acao === 'solicitar-acesso') { enviar(CONTRATO.eventos.solicitarAcesso); meta('track', 'Lead', { content_name: 'solicitar_acesso' }); }
      else if (acao === 'loot-teams') { enviar(CONTRATO.eventos.lootTeams); meta('track', 'ViewContent', { content_name: 'teams' }); }
      else if (acao === 'contato') meta('track', 'Lead', { content_name: el.getAttribute('data-origem') || 'contato' });
    } catch (e) {}
  }, true);

  // 2b. (3.10.16) o Entrar, a aba do tour do Player (uma vez por aba) e a tela do simulador do Loot Teams (uma vez por tela)
  var detalhesFeitos = {};
  function umaVezPorDetalhe(evento, detalhe) {
    detalhe = detalheLimpo(detalhe);
    if (!detalhe || detalhesFeitos[evento + ':' + detalhe]) return;
    detalhesFeitos[evento + ':' + detalhe] = true;
    enviar(evento, { detalhe: detalhe });
  }

  document.addEventListener('click', function (ev) {
    try {
      var a = ev.target && ev.target.closest ? ev.target.closest('a[href]') : null;
      if (a && ENTRAR.test(a.href)) { enviar(CONTRATO.eventos.entrar); return; }
      var aba = ev.target && ev.target.closest ? ev.target.closest('[data-tour] [role="tab"]') : null;
      if (aba && aba.id) umaVezPorDetalhe(CONTRATO.eventos.tourPlayer, aba.id.replace(/^aba-/, ''));
    } catch (e) {}
  }, true);

  window.addEventListener('message', function (ev) {
    try {
      var sim = document.getElementById('simulador');
      if (!sim || ev.source !== sim.contentWindow || !ev.data || ev.data.lootSim !== 'tela') return;
      umaVezPorDetalhe(CONTRATO.eventos.visaoProduto, ev.data.valor);
    } catch (e) {}
  });

  // 2c. (3.10.16) engajado e o tempo na página: só o tempo com a aba à vista conta; cada vez que a aba some ou a página fecha, vão os
  //     segundos desde o último envio (sendBeacon: chega mesmo fechando). O app soma os envios da página.
  // vistoMs: o tempo à vista ainda não mandado; totalMs: o da página inteira (a régua do engajado)
  var vistoMs = 0, totalMs = 0, desde = document.visibilityState === 'hidden' ? null : Date.now(), relogio = null;
  function agoraVisto() { return totalMs + (desde === null ? 0 : Date.now() - desde); }
  function engajou() { umaVez(CONTRATO.eventos.engajado); }
  function armarEngajado() {
    if (feitos[CONTRATO.eventos.engajado] || desde === null) return;
    clearTimeout(relogio);
    relogio = setTimeout(engajou, Math.max(0, CONTRATO.engajadoMs - agoraVisto()));
  }
  function mandarTempo() {
    try {
      if (desde !== null) { var d = Date.now() - desde; vistoMs += d; totalMs += d; desde = null; }
      clearTimeout(relogio);
      var s = Math.min(CONTRATO.tetoDeSegundos, Math.floor(vistoMs / 1000));
      if (s < 1) return;
      vistoMs -= s * 1000;
      enviar(CONTRATO.eventos.tempoNaPagina, { segundos: s });
    } catch (e) {}
  }
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'hidden') mandarTempo();
    else if (desde === null) { desde = Date.now(); armarEngajado(); }
  });
  window.addEventListener('pagehide', mandarTempo);

  // 4. o aviso de cookies e o Meta Pixel
  var escolha = null;
  try { escolha = window.localStorage.getItem(META.chaveDaEscolha); } catch (e) { escolha = null; }
  var metaLigada = false;

  function meta() {
    if (!metaLigada || typeof window.fbq !== 'function') return;
    try { window.fbq.apply(null, arguments); } catch (e) {}
  }

  function ligarMeta() {
    if (metaLigada || privado) return;
    metaLigada = true;
    try {
      // o código padrão da Meta (fbevents.js), carregado só agora
      (function (f, b, e, v, n, t, s) {
        if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
        if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = [];
        t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s);
      })(window, document, 'script', META.script);
      window.fbq('init', META.pixel);
      window.fbq('track', 'PageView');
      var planos = document.getElementById('planos');
      if (planos && 'IntersectionObserver' in window) {
        var vigia = new IntersectionObserver(function (es) {
          for (var i = 0; i < es.length; i++) if (es[i].isIntersecting) { meta('track', 'ViewContent', { content_name: 'planos' }); vigia.disconnect(); return; }
        }, { threshold: 0.3 });
        vigia.observe(planos);
      }
    } catch (e) {}
  }

  function apagarCookiesDaMeta() {
    try {
      var nomes = ['_fbp', '_fbc'];
      var host = window.location.hostname.replace(/^www\./, '');
      for (var i = 0; i < nomes.length; i++) {
        document.cookie = nomes[i] + '=; Max-Age=0; path=/';
        document.cookie = nomes[i] + '=; Max-Age=0; path=/; domain=.' + host;
      }
    } catch (e) {}
  }

  function aviso() { return document.getElementById('cookies'); }

  function mostrarAviso(sim) {
    var a = aviso();
    if (!a) return;
    if (sim) { a.hidden = false; var b = a.querySelector('[data-cookies="sim"]'); if (b && a.getAttribute('data-foco') === '1') b.focus(); }
    else a.hidden = true;
  }

  function escolher(valor) {
    escolha = valor;
    try { window.localStorage.setItem(META.chaveDaEscolha, valor); } catch (e) {}
    mostrarAviso(false);
    if (valor === 'sim') ligarMeta();
    else if (metaLigada) { apagarCookiesDaMeta(); window.location.reload(); }
    else apagarCookiesDaMeta();
  }

  document.addEventListener('click', function (ev) {
    try {
      var el = ev.target && ev.target.closest ? ev.target.closest('[data-cookies]') : null;
      if (!el) return;
      var v = el.getAttribute('data-cookies');
      if (v === 'sim' || v === 'nao') { ev.preventDefault(); escolher(v); }
      else if (v === 'abrir') {
        ev.preventDefault();
        var a = aviso();
        if (a) { a.setAttribute('data-foco', '1'); mostrarAviso(true); }
      }
    } catch (e) {}
  });

  function iniciarCookies() {
    // DNT/GPC: o aviso nem aparece e a Meta não carrega; o botão do rodapé some
    if (privado) {
      var bs = document.querySelectorAll('[data-cookies="abrir"]');
      for (var i = 0; i < bs.length; i++) bs[i].hidden = true;
      return;
    }
    if (escolha === 'sim') ligarMeta();
    else if (escolha !== 'nao') mostrarAviso(true);
  }

  function rolagem() {
    try {
      var d = document.documentElement, b = document.body;
      var topo = window.pageYOffset || d.scrollTop || (b && b.scrollTop) || 0;
      var total = (d.scrollHeight || (b && b.scrollHeight) || 0) - (window.innerHeight || d.clientHeight);
      if (total <= 0) return;
      var p = ((topo + 1) / total) * 100;
      if (p >= 50) { umaVez(CONTRATO.eventos.rolagem50); engajou(); }
      if (p >= 90) umaVez(CONTRATO.eventos.rolagem90);
      if (feitos[CONTRATO.eventos.rolagem50] && feitos[CONTRATO.eventos.rolagem90]) window.removeEventListener('scroll', rolagem);
    } catch (e) {}
  }

  // 3. a barra de endereço sem utm/fbclid (os valores já foram lidos acima)
  function limparEndereco() {
    try {
      var u = new URL(window.location.href);
      var lixo = ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'utm_id', 'fbclid', 'gclid', 'gbraid', 'wbraid', 'igshid', 'mc_cid', 'mc_eid'];
      var mudou = false;
      for (var i = 0; i < lixo.length; i++) if (u.searchParams.has(lixo[i])) { u.searchParams['delete'](lixo[i]); mudou = true; }
      if (mudou) {
        var q = u.searchParams.toString();
        window.history.replaceState(window.history.state, '', u.pathname + (q ? '?' + q : '') + u.hash);
      }
    } catch (e) {}
  }

  function iniciar() {
    iniciarCookies();
    prepararLinks();
    umaVez(CONTRATO.eventos.visita);
    armarEngajado();
    window.addEventListener('scroll', rolagem, { passive: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar);
  else iniciar();
  // o conteúdo que outro script desenhou depois (o blog: assets/loot-blog.js) ganha os mesmos links
  document.addEventListener('loot:conteudo', prepararLinks);
  window.addEventListener('load', function () { setTimeout(limparEndereco, 600); });
})();
