#!/usr/bin/env python3
# ============================================================================
# O TESTE DO tools/blog.py (3.10.6). Só biblioteca padrão. Roda numa CÓPIA do repositório (a árvore de verdade nunca é tocada), com um
# app de mentira (a rota pública /api/public/blog e a rota da imagem) num servidor local:
#   1. dois posts: a lista e cada post nos 4 idiomas, a imagem baixada, o JSON-LD, a chamada com a utm do blog, o link "Blog" na página
#      principal e no Loot Teams, o sitemap com a lista e os posts (hreflang), o ler.html fora do sitemap (noindex), o posts.json;
#      o que vier a mais na rota (um campo da versão completa) não aparece em lugar nenhum;
#   2. rodar de novo não muda nada (idempotente);
#   3. um post sai da rota: a página e a imagem dele saem; o sitemap também;
#   4. a rota fora do ar (500) ou fora do contrato: o script PARA e a árvore fica igual;
#   5. nenhum post: a lista diz que os primeiros saem em breve e o link "Blog" some;
#   6. os textos fixos do blog (TEXTOS) não dizem, em nenhum idioma, que os números vêm dos usuários do Loot nem falam em sorte
#      (a mesma régua do banco: a da origem dos números e a da sorte, 20266930/20266196);
#   7. só "Loot" (founder 27/12): o nome interno do espaço de estudos não aparece em nenhum arquivo gerado nem servido pela landing;
#   8. imagem por idioma (a reserva do PT resolvida pelo app) e post só de texto (sem figura, sem capa);
#   9. (3.10.10) a trava da fiação: toda página do blog, nos 4 idiomas, tem o cabeçalho dos idiomas (idiomas:cabecalho) e o seletor
#      leva à MESMA página no outro idioma; o sitemap tem a lista e cada post. E o mesmo com o caminho do Windows (ntpath: barra
#      invertida na raiz e na pasta, '/' no nome da página), que é onde o founder roda (3.10.9 saiu no ar sem a fiação do blog).
#  10. (3.10.11) o menu de toda página do blog é o da home do idioma (os itens levando às seções da home, o Blog como página atual) e
#      o link "Blog" está na home e no Loot Teams dos 4 idiomas; nas duas gerações (Linux e Windows).
#  11. (3.10.12, founder 01/01/2027) o rodapé: no Contato, o Instagram e o Discord da comunidade, cada um com o ícone (SVG com aria-hidden),
#      em nova aba, com o texto do idioma; em toda página do blog, na home e no Loot Teams, e nas páginas fixas (guias, manuais, privacidade,
#      termos) dos 4 idiomas; o Discord no sameAs do JSON-LD. A home sem o Discord no rodapé: o blog.py PARA e a árvore fica igual.
# Uso: python3 tools/teste_blog.py   (termina em TESTE_BLOG_OK)
# ============================================================================
import hashlib, http.server, json, os, re, shutil, struct, subprocess, sys, tempfile, threading, unicodedata, zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALHAS = []


def ok(cond, nome):
    print(('  ok    ' if cond else '  MAL   ') + nome)
    if not cond:
        FALHAS.append(nome)


def png(w, h, cor):
    linha = b'\x00' + bytes(cor) * w
    bruto = zlib.compress(linha * h)
    bloco = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + bloco(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + bloco(b'IDAT', bruto) + bloco(b'IEND', b'')


def curto(i, n):
    return {'titulo': f'Post {n} em {i}', 'ideia': f'A ideia principal do post {n} em {i}, curta e direta.\n\nO segundo parágrafo do post {n}.',
            'alt': f'Gráfico do post {n} em {i}', 'corpo_md': 'COMPLETO_DO_LOOT'}


ESTADO = {'posts': [], 'status': 200, 'bruto': None, 'pedidos': []}
IMAGENS = {'0123456789abcdef0123456789abcdef': png(120, 68, (62, 187, 195)), 'fedcba9876543210fedcba9876543210': png(120, 68, (200, 200, 200))}


class App(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        caminho = self.path.split('?', 1)[0] if self.path.startswith('/api/public/blog?') else self.path
        if caminho == '/api/public/blog':
            ESTADO['pedidos'].append(self.path)
            if ESTADO['status'] != 200:
                self.send_response(ESTADO['status']); self.end_headers(); return
            corpo = (ESTADO['bruto'] or json.dumps({'posts': ESTADO['posts'], 'gerado_em': '2026-12-28T00:00:00Z'})).encode()
            self.send_response(200); self.send_header('Content-Type', 'application/json'); self.end_headers(); self.wfile.write(corpo); return
        m = re.match(r'^/api/public/blog/imagem/([a-z0-9-]+)/(?:pt|en|es|ru)\?v=([0-9a-f]+)$', self.path)
        if m and m.group(2) in IMAGENS:
            self.send_response(200); self.send_header('Content-Type', 'image/png'); self.end_headers(); self.wfile.write(IMAGENS[m.group(2)]); return
        self.send_response(404); self.end_headers()


def arvore(d):
    h = hashlib.sha256()
    for raiz, pastas, arqs in os.walk(d):
        pastas.sort()
        for a in sorted(arqs):
            p = os.path.join(raiz, a)
            h.update(os.path.relpath(p, d).encode()); h.update(open(p, 'rb').read())
    return h.hexdigest()


def datas(d):
    """o caminho e a data de modificação de cada arquivo (rodar de novo sem mudança não pode tocar em nenhum)"""
    return {os.path.relpath(os.path.join(r, a), d): os.stat(os.path.join(r, a)).st_mtime_ns for r, _, fs in os.walk(d) for a in fs}


def ler(d, rel):
    return open(os.path.join(d, rel), encoding='utf-8').read()


# o Windows simulado (3.10.10): o blog.py roda com os.path = ntpath e a raiz em barra invertida (C:\\...\\site, como no PC do founder);
# só o acesso ao disco desfaz a barra (o disco aqui é Linux). As chaves que o gerador monta são as do Windows, que é o que importa.
WINDOWS = r'''
import builtins, ntpath, os as _os, sys, types
d, args = sys.argv[1], sys.argv[2:]
disco = lambda p: p.replace('\\', '/') if isinstance(p, str) else p
caminho = types.ModuleType('ntpath_sim')
for k in dir(ntpath):
    if not k.startswith('__'):
        setattr(caminho, k, getattr(ntpath, k))
caminho.exists = lambda p: _os.path.exists(disco(p))
caminho.isdir = lambda p: _os.path.isdir(disco(p))
caminho.isfile = lambda p: _os.path.isfile(disco(p))
class Os:
    path = caminho
    sep = '\\'
    def __getattr__(self, k):
        f = getattr(_os, k)
        return (lambda p, *a, **kw: f(disco(p), *a, **kw)) if callable(f) else f
abrir = lambda p, *a, **kw: builtins.open(disco(p), *a, **kw)
sys.path.insert(0, _os.path.join(d, 'tools'))
import idiomas, blog
win = d.replace('/', '\\')
for m in (idiomas, blog):
    m.os, m.open, m.RAIZ = Os(), abrir, win
blog.main(args)
'''


def fiacao(d, posts, rotulo):
    """a trava (3.10.10): cada página do blog nos 4 idiomas com o cabeçalho dos idiomas e o seletor para a mesma página; o sitemap com o blog"""
    base = {'pt': '/', 'en': '/en/', 'es': '/es/', 'ru': '/ru/'}
    sm = ler(d, 'sitemap.xml')
    for nome in ['index.html', 'ler.html'] + [f'{x}.html' for x in posts]:
        for l, b in base.items():
            rel = f'{b[1:]}blog/{nome}'
            s = ler(d, rel) if os.path.exists(os.path.join(d, rel)) else ''
            sel = re.search(r'<!-- idiomas:seletor -->([\s\S]*?)<!-- /idiomas:seletor -->', s)
            alvo = lambda o: f'{base[o]}blog/{"" if nome == "index.html" else nome}'
            ok(s.count('<!-- idiomas:cabecalho -->') == 1 and '.idiomas' in s and sel and s.count('<!-- idiomas:seletor -->') == 1
               and all(f'href="{alvo(o)}" hreflang="{o}"' in sel.group(1) for o in base),
               f'{rotulo}{rel}: o cabeçalho dos idiomas e o seletor para a mesma página nos 4 idiomas')
            if nome != 'ler.html':
                ok(f'<loc>https://www.lootdeep.com{alvo(l)}</loc>' in sm, f'{rotulo}{rel}: no sitemap')
            menu(d, l, b, s, f'{rotulo}{rel}')
            rodape(s, l, f'{rotulo}{rel}')
    # o link "Blog" na página principal e no Loot Teams, nos 4 idiomas (menu e rodapé)
    for l, b in base.items():
        for pag in ('index.html', 'teams.html'):
            s = ler(d, f'{b[1:]}{pag}')
            ok(s.count('<!-- blog:link -->') == 2 and s.count(f'<!-- blog:link --><a class="lnk" href="{b}blog/">') == 2,
               f'{rotulo}{b[1:]}{pag}: o link "Blog" no menu e no rodapé, para o blog do idioma')
            rodape(s, l, f'{rotulo}{b[1:]}{pag}')
            ok(f'"sameAs": ["{INSTAGRAM}", "{DISCORD}"]' in s, f'{rotulo}{b[1:]}{pag}: o Instagram e o Discord no sameAs do JSON-LD')


INSTAGRAM, DISCORD = 'https://www.instagram.com/loot.deep/', 'https://discord.gg/5tpqQ5s8gQ'
COMUNIDADE = {'pt': 'Comunidade no Discord', 'en': 'Discord community', 'es': 'Comunidad en Discord', 'ru': 'Сообщество в Discord'}


def rodape(s, l, rotulo):
    """(3.10.12) no rodapé, o Instagram e o Discord com o ícone (SVG aria-hidden), em nova aba, e o texto do idioma"""
    m = re.search(r'<footer>[\s\S]*?</footer>', s)
    f = m.group(0) if m else ''
    link = lambda url, txt: re.search(r'<a (class="lnk" )?href="' + re.escape(url) + r'" target="_blank" rel="noopener"[^>]*><svg [^>]*aria-hidden="true"[^>]*>[\s\S]*?</svg>'
                                      + re.escape(txt) + '</a>', f)
    ok(f.count(INSTAGRAM) == 1 and f.count(DISCORD) == 1 and link(INSTAGRAM, '@loot.deep') and link(DISCORD, COMUNIDADE[l]),
       f'{rotulo}: o rodapé com o Instagram e o Discord ("{COMUNIDADE[l]}"), cada um com o ícone, em nova aba')


def nav_de(s):
    m = re.search(r'<nav class="nav"[\s\S]*?</nav>', s)
    return m.group(0) if m else ''


def menu(d, l, b, s, rotulo):
    """(3.10.11, founder 30/12) o menu da página do blog é o da home do idioma: os mesmos itens, as âncoras levando às seções da home
    do idioma (que existem lá), o "Blog" marcado como a página atual; o resto (Entrar, seletor, Loot Teams, Criar conta) igual"""
    home = ler(d, f'{b[1:]}index.html')
    nb, nh = nav_de(s), nav_de(home)
    links = lambda n: re.findall(r'<a class="lnk" href="([^"]*)"[^>]*>([^<]*)</a>', (re.search(r'<div class="nav-links">([\s\S]*?)</div>', n) or re.match('', '')).group(0))
    lh = [(h, t) for h, t in links(re.sub(r'<!-- blog:link -->[\s\S]*?<!-- /blog:link -->', '', nh))]
    lb = links(nb)
    ok(len(lh) >= 4 and all(h.startswith('#') and f'id="{h[1:]}"' in home for h, _ in lh), f'{rotulo}: (controle) a home do idioma tem as seções do menu')
    ok(lb == [(b + h, t) for h, t in lh] + [(f'{b}blog/', lb[-1][1] if lb else '')] and f'<a class="lnk" href="{b}blog/" aria-current="page">' in nb,
       f'{rotulo}: o menu com os itens da home ({", ".join(t for _, t in lh)}) levando a {b}#..., e o Blog como a página atual')
    tira = lambda n: re.sub(r'<!-- idiomas:seletor -->[\s\S]*?<!-- /idiomas:seletor -->', '', re.sub(r'<div class="nav-links">[\s\S]*?</div>', '', n))
    ok(nb and tira(nb).replace(f'href="{b}"', 'href="#topo"', 1) == tira(nh), f'{rotulo}: o resto do menu igual ao da home (logo leva à home do idioma)')


def main():
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), App)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    app = f'http://127.0.0.1:{srv.server_address[1]}'
    im = lambda slug, i, v: {'url': f'{app}/api/public/blog/imagem/{slug}/{i}?v={v}', 'largura': 1200, 'altura': 675}
    # o post 1: a imagem do PT (en e es usam a do PT, como o app resolve) e a do russo própria; o post 2: só de texto
    post = lambda slug, n, v, quando: {'slug': slug, 'tipo': 'estudo' if n == 1 else 'dica', 'sai_em': quando, 'ref_interna': 'COMPLETO_DO_LOOT',
                                       'imagens': ({'pt': im(slug, 'pt', v), 'en': im(slug, 'pt', v), 'es': im(slug, 'pt', v), 'ru': im(slug, 'ru', 'fedcba9876543210fedcba9876543210')}
                                                   if n == 1 else {'pt': None, 'en': None, 'es': None, 'ru': None}),
                                       'textos': {i: curto(i, n) for i in ['pt', 'en', 'es', 'ru']}}
    p1 = post('mil-inscricoes-nao-bastam-a1b2c3', 1, '0123456789abcdef0123456789abcdef', '2026-12-27T13:00:00.000Z')
    p2 = post('a-dica-do-bounty-d4e5f6', 2, 'fedcba9876543210fedcba9876543210', '2026-12-20T13:00:00.000Z')
    sys.path.insert(0, os.path.join(RAIZ, 'tools'))
    import blog as _blog  # noqa: E402  (os textos fixos: o rótulo do cadastro nos 4 idiomas)
    blog_textos = _blog.TEXTOS
    tmp = tempfile.mkdtemp(prefix='teste_blog_')
    d = os.path.join(tmp, 'site')
    shutil.copytree(RAIZ, d, ignore=shutil.ignore_patterns('.git', '__pycache__'))
    for a in ['blog', 'en/blog', 'es/blog', 'ru/blog']:
        shutil.rmtree(os.path.join(d, a), ignore_errors=True)
    roda = lambda: subprocess.run([sys.executable, '-I', os.path.join(d, 'tools', 'blog.py'), '--app', app], cwd=d, capture_output=True, text=True)
    try:
        print('== o blog da landing (tools/blog.py)')
        ESTADO['posts'] = [p2, p1]
        r = roda()
        ok(r.returncode == 0, f'gera com 2 posts ({r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-200:]})')
        for l, base in [('pt', 'blog'), ('en', 'en/blog'), ('es', 'es/blog'), ('ru', 'ru/blog')]:
            lista = ler(d, f'{base}/index.html')
            ok(lista.index('mil-inscricoes-nao-bastam-a1b2c3') < lista.index('a-dica-do-bounty-d4e5f6'), f'{l}: a lista do mais novo para o mais velho')
            ok(f'Post 1 em {l}' in lista and 'data-blog="lista"' in lista, f'{l}: a lista no idioma, com o script do blog')
            pg = ler(d, f'{base}/mil-inscricoes-nao-bastam-a1b2c3.html')
            ok(f'<h1 class="dp">Post 1 em {l}</h1>' in pg and pg.count('<p>') >= 2, f'{l}: o post com o título e os 2 parágrafos da ideia')
            ok('utm_source=blog&amp;utm_campaign=mil-inscricoes-nao-bastam-a1b2c3' in pg and 'data-acao="solicitar-acesso" data-utm="blog||mil-inscricoes-nao-bastam-a1b2c3"' in pg
               and 'utm_medium=site' not in pg, f'{l}: a chamada para o Loot com a utm do blog (o cadastro e "já tenho conta"; o utm_medium fica para o navegador)')
            # 3.10.16: a utm do blog com a origem do leitor (o script comum, depois do loot-site.js) e o caminho do post termina no slug
            ok(pg.index('/assets/loot-site.js') < pg.index('/assets/loot-blog-utm.js') and '/assets/loot-blog-utm.js' in lista
               and 'data-blog="post" data-slug="mil-inscricoes-nao-bastam-a1b2c3"' in pg, f'{l}: o post e a lista carregam o loot-blog-utm.js depois do loot-site.js')
            # 3.10.9 (founder 29/12): no lugar de "Solicitar acesso", "Cadastre-se no Loot e veja o post completo", e o cadastro volta ao post
            cad = re.search(r'<a class="btn btn-pri" href="([^"]+)"[^>]*data-volta="([^"]+)"[^>]*>([^<]+)</a>', pg)
            ok(cad and cad.group(3) == blog_textos[l]['cta_cadastro'] and 'Solicitar acesso' not in pg,
               f'{l}: o botão diz "{blog_textos[l]["cta_cadastro"]}" (não "Solicitar acesso")')
            ok(cad and cad.group(1).startswith('https://app.lootdeep.com/player-signup?') and '&amp;volta=/api/public/blog/abrir/mil-inscricoes-nao-bastam-a1b2c3' in cad.group(1)
               and cad.group(2) == '/api/public/blog/abrir/mil-inscricoes-nao-bastam-a1b2c3', f'{l}: o cadastro do Loot Player com a volta ao post completo (só caminho interno)')
            ok('data-volta="/api/public/blog/abrir"' in lista and blog_textos[l]['cta_cadastro_lista'] in lista, f'{l}: na lista, o cadastro volta à lista dos estudos no Loot')
            ok('https://app.lootdeep.com/api/public/blog/abrir/mil-inscricoes-nao-bastam-a1b2c3?' in pg, f'{l}: "já tenho conta" leva ao post completo pela porta do app')
            ok('"@type": "Article"' in pg and 'rel="canonical"' in pg and 'hreflang="ru"' in pg, f'{l}: JSON-LD de artigo, canonical e hreflang')
            dona = 'ru-fedcba9876543210' if l == 'ru' else 'pt-0123456789abcdef'
            ok(f'src="/blog/img/mil-inscricoes-nao-bastam-a1b2c3-{dona}.png"' in pg and 'width="1200" height="675"' in pg, f'{l}: a imagem do idioma ({dona[:2]}) local, com o tamanho')
            pg2 = ler(d, f'{base}/a-dica-do-bounty-d4e5f6.html')  # (3.10.10: não sombreia mais o post p2, que as gerações seguintes mandam à rota)
            ok('blog-figura' not in pg2 and 'class="capa" src="/blog/img/a-dica' not in lista, f'{l}: o post só de texto sem figura e sem capa')
            ok('noindex' in ler(d, f'{base}/ler.html'), f'{l}: ler.html é noindex')
            ok(app not in pg and app not in lista, f'{l}: nada aponta para o endereço de onde a rota foi lida')
        ok(ESTADO['pedidos'] and all(re.match(r'^/api/public/blog\?t=\d+$', x) for x in ESTADO['pedidos']), 'a rota é lida sem a cópia da CDN (?t=)')
        tudo = ''.join(ler(d, os.path.join(r_, a)) for r_, _, fs in os.walk(d) for a in fs if a.endswith(('.html', '.json', '.xml')) and ('blog' in r_ or a == 'sitemap.xml'))
        ok('COMPLETO_DO_LOOT' not in tudo, 'o que vier a mais na rota (campo da versão completa, ref interna) não sai em nenhuma página, no posts.json nem no sitemap')
        sm = ler(d, 'sitemap.xml')
        ok('<loc>https://www.lootdeep.com/blog/</loc>' in sm and '<loc>https://www.lootdeep.com/ru/blog/a-dica-do-bounty-d4e5f6.html</loc>' in sm, 'o sitemap com a lista e cada post nos 4 idiomas')
        ok('<lastmod>2026-12-27</lastmod>' in sm and 'ler.html' not in sm, 'o post no sitemap com a data da landing; o ler.html fora')
        ok('/teams.html</loc>' in sm, 'o Loot Teams continua no sitemap')
        for pag in ['index.html', 'teams.html', 'ru/index.html', 'es/teams.html']:
            s = ler(d, pag)
            ok(s.count('<!-- blog:link -->') == 2, f'{pag}: o link "Blog" no menu e no rodapé')
        ok(sorted(os.listdir(os.path.join(d, 'blog/img'))) == ['mil-inscricoes-nao-bastam-a1b2c3-pt-0123456789abcdef.png', 'mil-inscricoes-nao-bastam-a1b2c3-ru-fedcba9876543210.png'],
           'as imagens baixadas: a do PT uma vez (en e es usam o mesmo arquivo) e a do russo; o só de texto nenhuma')
        proibido = 'man' + 'tis'
        servidos = [os.path.join(r_, a) for r_, _, fs in os.walk(d) for a in fs if '.git' not in r_ and a.endswith(('.html', '.json', '.xml', '.js', '.css', '.py', '.md', '.txt'))]
        com = [os.path.relpath(x, d) for x in servidos if proibido in open(x, encoding='utf-8', errors='ignore').read().lower()]
        ok(not com, f'só "Loot": o nome interno não aparece em nenhum arquivo da landing {com[:5] or ""}')
        fiacao(d, ['mil-inscricoes-nao-bastam-a1b2c3', 'a-dica-do-bounty-d4e5f6'], '')
        pj = json.loads(ler(d, 'blog/posts.json'))
        ok([p['slug'] for p in pj['posts']] == ['mil-inscricoes-nao-bastam-a1b2c3', 'a-dica-do-bounty-d4e5f6'], 'o posts.json com os 2, na ordem')
        antes, datas_antes = arvore(d), datas(d)
        r = roda()
        ok(r.returncode == 0 and arvore(d) == antes, 'rodar de novo não muda nada (idempotente)')
        mexidos = sorted(k for k, v in datas(d).items() if datas_antes.get(k) != v)
        ok(not mexidos, f'rodar de novo não regrava nenhum arquivo, nem a data (termos, privacidade, teams, index e o sitemap ficam quietos) {mexidos[:6] or ""}')
        # a imagem com outro host na rota (o endereço público do app no servidor): o post entra e a imagem vem do app de onde a rota foi lida
        outro = json.loads(json.dumps(p1)); outro['slug'] = 'o-host-da-imagem-a1b2c3'
        for i_ in outro['imagens']: outro['imagens'][i_]['url'] = outro['imagens'][i_]['url'].replace(app, 'https://app.exemplo.com').replace('mil-inscricoes-nao-bastam-a1b2c3', outro['slug'])
        ESTADO['posts'] = [p2, p1, outro]
        r = roda()
        ok(r.returncode == 0 and os.path.exists(os.path.join(d, 'blog/o-host-da-imagem-a1b2c3.html')) and 'app.exemplo.com' not in ler(d, 'blog/o-host-da-imagem-a1b2c3.html')
           and any(n.startswith('o-host-da-imagem-a1b2c3-pt-') for n in os.listdir(os.path.join(d, 'blog/img'))),
           'a imagem com outro host na rota: o post entra e a imagem é baixada do app de onde a rota foi lida')
        ESTADO['posts'] = [p1]
        r = roda()
        ok(r.returncode == 0 and not os.path.exists(os.path.join(d, 'ru/blog/a-dica-do-bounty-d4e5f6.html'))
           and 'a-dica-do-bounty' not in ler(d, 'sitemap.xml') and 'a-dica-do-bounty' not in ler(d, 'es/blog/index.html'),
           'o post que saiu da rota: a página (4 idiomas), a imagem, o sitemap e a lista sem ele')
        antes = arvore(d)
        ESTADO['status'] = 500
        r = roda()
        ok(r.returncode != 0 and arvore(d) == antes, 'a rota fora do ar (500): o script para e a árvore fica igual')
        ESTADO['status'] = 200; ESTADO['bruto'] = '{"erro": true}'
        r = roda()
        ok(r.returncode != 0 and arvore(d) == antes, 'a rota fora do contrato: o script para e a árvore fica igual')
        # 11. (3.10.12) a home do idioma sem o Discord no rodapé: o script para antes de mexer em qualquer arquivo
        ESTADO['bruto'] = None
        en_home = ler(d, 'en/index.html')
        open(os.path.join(d, 'en/index.html'), 'w', encoding='utf-8', newline='\n').write(re.sub(r'<a class="lnk" href="' + re.escape(DISCORD) + r'"[\s\S]*?</a>', '', en_home, count=1))
        antes_sem = arvore(d)
        r = roda()
        ok(r.returncode != 0 and 'rodapé' in r.stderr and arvore(d) == antes_sem, 'a home sem o Discord no rodapé: o script para e a árvore fica igual')
        open(os.path.join(d, 'en/index.html'), 'w', encoding='utf-8', newline='\n').write(en_home)
        for l, b in [('pt', ''), ('en', 'en/'), ('es', 'es/'), ('ru', 'ru/')]:
            for pag in ('guias', 'manual-jogador', 'manual-coach', 'manual-eqty', 'privacidade', 'termos'):
                rodape(ler(d, f'{b}{pag}.html'), l, f'{b}{pag}.html')
        ESTADO['posts'] = [dict(p1, textos={'pt': curto('pt', 1)})]
        r = roda()
        ok(r.returncode == 0 and 'mil-inscricoes' not in ler(d, 'blog/index.html'), 'post sem os 4 idiomas é ignorado (a régua da rota)')
        # revisão de 28/12 (M1): o endereço com o nome interno não vira página, URL, utm nem link (a palavra vai partida, como no gerador)
        interno = 'o-estudo-do-' + 'man' + 'tis-a1b2c3'
        ESTADO['posts'] = [post(interno, 2, 'fedcba9876543210fedcba9876543210', '2026-12-26T13:00:00.000Z'),
                           post('a-dica-do-bounty-d4e5f6', 2, 'fedcba9876543210fedcba9876543210', '2026-12-20T13:00:00.000Z')]
        r = roda()
        ok(r.returncode == 0 and interno not in ler(d, 'blog/index.html') and not os.path.exists(os.path.join(d, f'blog/{interno}.html'))
           and interno not in ler(d, 'sitemap.xml') and 'a-dica-do-bounty' in ler(d, 'blog/index.html'),
           'o post com o nome interno no endereço é ignorado (nem página, nem sitemap, nem link); o resto segue')
        # revisão 2 de 28/12 (W1): no Windows, open(..., 'w') em modo texto grava CRLF e o git status do founder mostra a landing inteira
        sem_lf = [f'{a}:{n}' for a in ['blog.py', 'idiomas.py'] for n, x in enumerate(ler(d, f'tools/{a}').splitlines(), 1)
                  if re.search(r"'w'\s*,\s*encoding", x) and "newline='\\n'" not in x]
        ok(not sem_lf, f"toda escrita de texto do gerador grava LF (newline='\\n'), também no Windows {sem_lf or ''}")
        site = ler(d, 'assets/loot-site.js')
        ok('comVolta(acesso[i], linkComUtmPropria(acesso[i]) || destino)' in site and "u.searchParams.set('volta', v)" in site,
           'o loot-site.js troca a utm do botão sem perder a volta ao post (data-volta)')
        bu = ler(d, 'assets/loot-blog-utm.js')
        ok(all(x in bu for x in ["'utm.' + fonteDaVisita", "return 'landing'", "return 'direto'", "u.searchParams.set('utm_medium', meio)",
                                 "u.searchParams.set('utm_source', 'blog')", ".slice(0, 40)", "addEventListener('loot:conteudo', fechar)"]) and 'cookie' not in bu.split('*/', 1)[1]
           and 'localStorage' not in bu, 'o loot-blog-utm.js: utm.<fonte>, landing, o domínio do referrer ou direto; slug em 40; sem cookie nem armazenamento')
        ok(all(f"{k}: '{v}'" in site for k, v in [('engajado', 'engajado'), ('tempoNaPagina', 'tempo_na_pagina'), ('entrar', 'clique_entrar'),
                                                  ('tourPlayer', 'tour_player'), ('visaoProduto', 'visao_produto')])
           and "addEventListener('pagehide', mandarTempo)" in site and 'document.cookie = nomes' in site and site.count('document.cookie') == 2,
           'o loot-site.js manda ao tracker engajado, tempo na página (pagehide), Entrar, tour do Player e visão de produto, sem cookie novo')
        js = ler(d, 'assets/loot-blog.js')
        ok("data-volta=\"' + esc(volta) + '\"" in js and 'T.cadastro' in js and 'T.solicitar' not in js, 'o navegador (ler.html) desenha o mesmo cadastro com a volta')
        ok("NOME_INTERNO.test(p.slug)" in js, 'o navegador também não desenha post com o nome interno no endereço (loot-blog.js)')
        ESTADO['posts'] = []
        r = roda()
        ok(r.returncode == 0 and 'Os primeiros estudos saem em breve.' in ler(d, 'blog/index.html') and '<!-- blog:link -->' not in ler(d, 'index.html')
           and '<!-- blog:link -->' not in ler(d, 'ru/teams.html'), 'nenhum post: a lista diz "em breve" e o link "Blog" some do menu e do rodapé')
        # 9. o Windows (3.10.10): uma cópia nova, sem o blog, gerada com os caminhos do Windows; depois rodar de novo (com o blog no disco)
        d2 = os.path.join(tmp, 'site_win')
        shutil.copytree(RAIZ, d2, ignore=shutil.ignore_patterns('.git', '__pycache__'))
        for a in ['blog', 'en/blog', 'es/blog', 'ru/blog']:
            shutil.rmtree(os.path.join(d2, a), ignore_errors=True)
        open(os.path.join(tmp, 'windows.py'), 'w', encoding='utf-8', newline='\n').write(WINDOWS)
        roda_win = lambda: subprocess.run([sys.executable, '-I', os.path.join(tmp, 'windows.py'), d2, '--app', app], cwd=d2, capture_output=True, text=True)
        ESTADO['posts'] = [p2, p1]
        sm_antes = ler(d2, 'sitemap.xml')
        r = roda_win()
        ok(r.returncode == 0 and 'blog: 2 post(s)' in r.stdout, f'Windows: gera com 2 posts ({(r.stdout.strip() or r.stderr.strip())[-200:]})')
        ok(not [x for x in os.listdir(d2) if '\\' in x], 'Windows: nenhum arquivo com barra invertida no nome (o disco simulado é o mesmo)')
        fiacao(d2, ['mil-inscricoes-nao-bastam-a1b2c3', 'a-dica-do-bounty-d4e5f6'], 'Windows: ')
        ok(ler(d2, 'sitemap.xml') != sm_antes, 'Windows: o sitemap mudou (ganhou o blog)')
        for pag in ['index.html', 'en/index.html', 'ru/teams.html']:
            ok(ler(d2, pag).count('<!-- blog:link -->') == 2, f'Windows: {pag} com o link "Blog" no menu e no rodapé')
        antes = arvore(d2)
        r = roda_win()
        ok(r.returncode == 0 and arvore(d2) == antes, 'Windows: rodar de novo (o blog já no disco) não muda nada')
        # 6. os textos fixos do blog: a régua do banco (a da origem dos números e a da sorte)
        sys.path.insert(0, os.path.join(d, 'tools'))
        import blog  # noqa: E402
        # revisão de 29/12 (1): o slug e a imagem por fullmatch (o $ do re aceitava um \n no fim)
        bom = dict(p1); ok(blog.post_ok(bom), 'controle: o post bom passa na régua')
        ok(not blog.post_ok(dict(p1, slug=p1['slug'] + '\n')), 'o slug com \\n no fim é recusado')
        ruim = json.loads(json.dumps(p1)); ruim['imagens']['pt']['url'] += '\n'
        ok(not blog.post_ok(ruim), 'a URL da imagem com \\n no fim é recusada')
        # a normalização do banco (fn_loot_nick_norm): minúsculas e sem acento SÓ nas letras latinas (o cirílico fica como está)
        tira = lambda c: ''.join(x for x in unicodedata.normalize('NFD', c) if unicodedata.category(x) != 'Mn')
        norm = lambda s: ''.join(tira(c) if ord(c) < 0x250 else c for c in s.lower())
        origem = [r'\b(usuari[oa]s?|jogador(es|as?)?|membros?|clientes?|assinantes?|maos|dados|base|historicos?|registros?)\s+(do|da|de)\s+loot\b',
                  r'\bnoss[oa]s\s+(usuari|jogador|membro|cliente|assinante|time|base)', r"\bloot('s)?\s+(users|players|members|customers|clients|subscribers|data|database|hands)\b",
                  r'\b(users?|players?|members?|customers?|clients?|subscribers?|hands|data)\s+(of|from)\s+loot\b', r'\bour\s+(users?|players?|members?|customers?|clients?|subscribers?|database)\b',
                  r'\b(usuari[oa]s?|jugador(es|as?)?|miembros?|clientes?|suscriptor(es)?|manos|datos|base)\s+(de|del)\s+loot\b', r'\bnuestr[oa]s\s+(usuari|jugador|miembro|cliente|suscriptor|equipo|base)',
                  r'(пользовател|игрок|участник|клиент|подписчик|раздач|данн|баз[аеуыо])[а-яё]*\s+loot', r'loot[а-яё-]*\s+(пользовател|игрок|участник|клиент|данн|раздач|баз)',
                  r'(^|[^а-яё])наш(и|их|им|ими|его|ей|у)?\s+(пользовател|игрок|участник|клиент|подписчик|баз)',
                  r'\b(sorte|sortud|luck|lucky|unlucky|suerte|suertud|afortunad)', r'удач|везени|везуч']
        achados = [(l, k) for l, t in blog.TEXTOS.items() for k, v in t.items() if isinstance(v, str) and any(re.search(p, norm(v)) for p in origem)]
        ok(not achados, f'os textos fixos do blog não dizem de onde vêm os números nem falam em sorte, nos 4 idiomas {achados or ""}')
        ok(all(re.search(p, norm(x)) for p, x in [(origem[0], 'Medimos as mãos dos jogadores do Loot'), (origem[7], 'по данным пользователей Loot')]),
           'a régua do teste pega a frase proibida (controle)')
    finally:
        srv.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    if FALHAS:
        print(f'TESTE_BLOG_FALHOU ({len(FALHAS)})'); sys.exit(1)
    print('TESTE_BLOG_OK')


if __name__ == '__main__':
    main()
