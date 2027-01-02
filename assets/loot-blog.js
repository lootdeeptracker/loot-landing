/*
 * loot-blog.js · o blog da landing (3.10.6; founder, 25/12/2026 23h08). Só nas páginas do blog (/blog/ e /<idioma>/blog/).
 * O HTML que o tools/blog.py gera é o principal (o Google lê, e a página abre mesmo sem esta rota). Este script só COMPLETA entre uma
 * geração e outra, lendo a rota pública do app (só a versão curta, cache de 5 minutos):
 *   · a LISTA: mostra o que está no ar agora (o post novo aparece; o que saiu do ar some). Sem resposta, fica a lista gerada.
 *   · o POST: se a rota responde e o post não está mais nela, a página diz que ele saiu do ar (e pede ao Google para não indexar);
 *     se o texto ou a imagem mudaram no /admin, a página mostra o de agora.
 *   · o LER (/blog/ler.html?p=<slug>): o post que entrou depois da última geração, desenhado aqui. Sem resposta da rota, tenta o
 *     retrato da última geração (/blog/posts.json); sem nada, diz que não deu para carregar.
 * Os textos fixos vêm da própria página (data-textos, nos 4 idiomas, do tools/blog.py). Nada de cookie, de armazenamento nem de
 * identificador; qualquer falha é silenciosa e deixa o HTML como está.
 */
(function () {
  'use strict';

  var ROTA = 'https://app.lootdeep.com/api/public/blog';
  var APP = 'https://app.lootdeep.com';
  var ESPERA_MS = 4000;
  var raiz = document.querySelector('[data-blog]');
  if (!raiz) return;
  var modo = raiz.getAttribute('data-blog');
  var T;
  try { T = JSON.parse(raiz.getAttribute('data-textos') || '{}'); } catch (e) { return; }
  var L = T.l || 'pt';
  var SLUG = /^[a-z0-9][a-z0-9-]{2,80}$/;
  // só "Loot" na landing, inclusive no endereço (a mesma trava do tools/blog.py; a palavra vai partida)
  var NOME_INTERNO = new RegExp('man' + 'tis|' + 'ман' + 'тис', 'i');

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  }
  function data(iso) {
    try { return new Date(iso).toLocaleDateString(T.intl || 'pt-BR', { day: 'numeric', month: 'long', year: 'numeric' }); } catch (e) { return ''; }
  }
  function paragrafos(txt) {
    return String(txt || '').trim().split(/\n\s*\n/).filter(function (p) { return p.trim(); })
      .map(function (p) { return '<p>' + esc(p.split(/\s+/).join(' ')) + '</p>'; }).join('');
  }
  // (3.10.16) o utm_medium (a origem do leitor) quem põe é o loot-blog-utm.js, em todo link do post para o app
  function utm(campanha) { return 'utm_source=blog&utm_campaign=' + encodeURIComponent(String(campanha).slice(0, 40)); }
  function linkDoPost(slug) {
    return (T.gerados || []).indexOf(slug) >= 0 ? T.blog + slug + '.html' : T.blog + 'ler.html?p=' + encodeURIComponent(slug);
  }
  // o post conferido (a mesma régua da rota e do tools/blog.py): fora dela, não se desenha
  function valido(p) {
    if (!p || !SLUG.test(p.slug || '') || NOME_INTERNO.test(p.slug) || !T.tipos || !T.tipos[p.tipo] || !p.textos || !p.textos[L] || !p.imagens || typeof p.imagens !== 'object') return false;
    var t = p.textos[L], im = p.imagens[L];
    // a imagem do idioma (a reserva do PT o app já resolveu); null = só texto
    if (im != null && (typeof im.url !== 'string' || typeof t.alt !== 'string')) return false;
    return typeof t.titulo === 'string' && typeof t.ideia === 'string';
  }
  function imagem(p) { return p.imagens ? p.imagens[L] : null; }
  function dimensoes(p) {
    var im = imagem(p), w = im && im.largura, h = im && im.altura;
    return w > 0 && h > 0 ? ' width="' + Math.floor(w) + '" height="' + Math.floor(h) + '"' : '';
  }
  function chamada(slug) {
    var camp = slug || 'blog';
    var conta = slug ? APP + '/api/public/blog/abrir/' + slug + '?' + utm(slug) : APP + '/api/public/blog/abrir?' + utm('blog');
    // 3.10.9 (founder 29/12): "Cadastre-se no Loot e veja o post completo": depois do cadastro, o post completo (só caminho interno)
    var volta = slug ? '/api/public/blog/abrir/' + slug : '/api/public/blog/abrir';
    return '<section class="card blog-chamada"><h2 class="dp">' + esc(T.cta_titulo) + '</h2><p>' + esc(T.cta_texto) + '</p><div class="botoes">' +
      '<a class="btn btn-pri" href="' + esc(APP + '/player-signup?' + utm(camp) + '&volta=' + encodeURIComponent(volta)) + '" data-acao="solicitar-acesso" data-utm="blog||' + esc(String(camp).slice(0, 40)) + '" data-volta="' + esc(volta) + '">' + esc(T.cadastro) + '</a>' +
      '<a class="btn btn-gh" href="' + esc(conta) + '">' + esc(T.cta_conta) + '</a></div></section>';
  }
  function corpoDoPost(p, img) {
    var t = p.textos[L];
    return '<p class="blog-meta"><span class="blog-tipo">' + esc(T.tipos[p.tipo]) + '</span><time datetime="' + esc(p.sai_em) + '">' + esc(data(p.sai_em)) + '</time></p>' +
      '<h1 class="dp">' + esc(t.titulo) + '</h1><div class="blog-ideia">' + paragrafos(t.ideia) + '</div>' +
      (imagem(p) ? '<figure class="card blog-figura"><img src="' + esc(img || imagem(p).url) + '" alt="' + esc(t.alt) + '"' + dimensoes(p) + ' decoding="async" /></figure>' : '') + chamada(p.slug);
  }
  function cartao(p) {
    var t = p.textos[L];
    var primeiro = String(t.ideia).trim().split(/\n\s*\n/)[0].split(/\s+/).join(' ');
    return '<li><a class="card blog-card" href="' + esc(linkDoPost(p.slug)) + '">' + (imagem(p) ? '<img class="capa" src="' + esc(imagem(p).url) + '" alt="' + esc(t.alt) + '"' + dimensoes(p) +
      ' loading="lazy" decoding="async" />' : '') + '<div class="corpo"><p class="blog-meta"><span class="blog-tipo">' + esc(T.tipos[p.tipo]) + '</span><time datetime="' + esc(p.sai_em) + '">' +
      esc(data(p.sai_em)) + '</time></p><h2>' + esc(t.titulo) + '</h2><p class="resumo">' + esc(primeiro) + '</p><span class="ler">' + esc(T.ler) + ' →</span></div></a></li>';
  }
  function aviso(txt) { return '<p class="card blog-aviso" data-blog-aviso>' + esc(txt) + '</p>'; }
  // a página mudou por dentro: o loot-site.js prepara os links novos (a utm da visita no Solicitar acesso e nos links do site)
  function avisarLinks() { try { document.dispatchEvent(new CustomEvent('loot:conteudo')); } catch (e) {} }
  function semIndice() {
    var m = document.querySelector('meta[name="robots"]');
    if (m) m.setAttribute('content', 'noindex, follow');
  }
  // as datas do HTML estático saíram no fuso do founder: aqui, no fuso e no idioma de quem lê
  function refazerDatas() {
    [].forEach.call(document.querySelectorAll('time[datetime]'), function (el) { var d = data(el.getAttribute('datetime')); if (d) el.textContent = d; });
  }

  function ler(url, ok, falhou) {
    var feito = false;
    var ctl = window.AbortController ? new AbortController() : null;
    var limite = setTimeout(function () { if (ctl) ctl.abort(); if (!feito) { feito = true; falhou(); } }, ESPERA_MS);
    try {
      fetch(url, { credentials: 'omit', signal: ctl ? ctl.signal : undefined })
        .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
        .then(function (j) {
          clearTimeout(limite);
          if (feito) return;
          feito = true;
          if (j && Object.prototype.toString.call(j.posts) === '[object Array]') ok(j.posts.filter(valido)); else falhou();
        })['catch'](function () { clearTimeout(limite); if (!feito) { feito = true; falhou(); } });
    } catch (e) { clearTimeout(limite); if (!feito) { feito = true; falhou(); } }
  }

  refazerDatas();

  if (modo === 'lista') {
    var grade = raiz.querySelector('[data-blog-grade]');
    ler(ROTA, function (posts) {
      if (!grade) return;
      grade.innerHTML = posts.map(cartao).join('');
      var a = raiz.querySelector('[data-blog-aviso]');
      if (posts.length && a) a.parentNode.removeChild(a);
      if (!posts.length && !a) grade.insertAdjacentHTML('afterend', aviso(T.vazio));
      avisarLinks();
    }, function () { /* sem resposta: fica a lista da última geração */ });
    return;
  }

  var corpo = raiz.querySelector('[data-blog-corpo]');
  if (!corpo) return;

  if (modo === 'post') {
    var slug = raiz.getAttribute('data-slug'), local = raiz.getAttribute('data-imagem') || '';
    ler(ROTA, function (posts) {
      var p = null;
      for (var i = 0; i < posts.length; i++) if (posts[i].slug === slug) p = posts[i];
      if (!p) { corpo.innerHTML = aviso(T.saiu); semIndice(); return; }
      // a mesma imagem da geração fica (sem piscar; o arquivo é <slug>-<idioma>-<versão 16>); a imagem nova vem da rota
      var im = imagem(p), m = im ? /\/imagem\/[a-z0-9-]+\/([a-z]{2})\?v=([0-9a-f]{16})/.exec(im.url) : null;
      var mesma = m && local && local.indexOf('-' + m[1] + '-' + m[2] + '.') > 0;
      corpo.innerHTML = corpoDoPost(p, mesma ? '/blog/img/' + local : null);
      avisarLinks();
    }, function () { /* sem resposta: fica o post da última geração */ });
    return;
  }

  if (modo === 'ler') {
    var pedido = null;
    try { pedido = new URLSearchParams(window.location.search).get('p'); } catch (e) { pedido = null; }
    // o seletor de idioma leva o post junto (o ler.html de cada idioma recebe o mesmo ?p=)
    if (pedido && SLUG.test(pedido)) {
      [].forEach.call(document.querySelectorAll('.idiomas a, .idiomas-m a'), function (a) {
        var h = a.getAttribute('href') || '';
        if (/\/blog\/ler\.html$/.test(h)) a.setAttribute('href', h + '?p=' + encodeURIComponent(pedido));
      });
    }
    var mostrar = function (posts, fonte) {
      var p = null;
      for (var i = 0; i < posts.length; i++) if (posts[i].slug === pedido) p = posts[i];
      if (!p) { corpo.innerHTML = aviso(fonte === 'rota' ? T.saiu : T.falhou); return; }
      // já tem página gerada: vai para ela (o endereço que o Google conhece)
      if ((T.gerados || []).indexOf(p.slug) >= 0 && fonte === 'rota') { window.location.replace(T.blog + p.slug + '.html'); return; }
      corpo.innerHTML = corpoDoPost(p);
      document.title = p.textos[L].titulo + ' · Loot';
      avisarLinks();
    };
    if (!pedido || !SLUG.test(pedido)) { corpo.innerHTML = aviso(T.saiu); return; }
    ler(ROTA, function (posts) { mostrar(posts, 'rota'); }, function () {
      // a rota não respondeu: o retrato da última geração (só os posts que já estavam nela)
      ler('/blog/posts.json', function (posts) { mostrar(posts, 'retrato'); }, function () { corpo.innerHTML = aviso(T.falhou); });
    });
  }
})();
