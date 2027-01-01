#!/usr/bin/env python3
# ============================================================================
# OS IDIOMAS DO SITE (09/10/2026). Português na raiz; inglês, russo e espanhol em /en/, /ru/ e /es/, com o MESMO nome
# de arquivo. Este script põe a "fiação" em todas as páginas, nos quatro idiomas, e pode rodar de novo sem duplicar
# nada (tudo o que ele escreve fica entre marcadores `idiomas:`):
#   - o seletor PT · EN · RU · ES no menu, que leva à MESMA página no outro idioma e guarda a escolha;
#   - canonical, og:url, og:locale e os hreflang de cada página (o Google indexa cada idioma separado);
#   - nas páginas em português, a ida automática ao idioma do navegador na PRIMEIRA visita (navegador sem nenhum dos
#     quatro vai para o inglês; nunca para robô de busca, nunca depois de a pessoa escolher um idioma no seletor);
#   - os caminhos de assets nas pastas de idioma (`./assets/` → `/assets/`) e o simulador de cada idioma;
#   - a Oswald como reserva da Pathway Gothic One, que não tem letras russas (o mesmo que o app faz nos títulos);
#   - o sitemap com as quatro versões de cada página.
# Uso: python3 tools/idiomas.py   (na raiz do repositório)
# 🔒 O texto traduzido NÃO sai daqui: cada /<idioma>/arquivo.html é a tradução do arquivo da raiz. Mudou o português,
#    muda as três traduções e roda este script.
# ============================================================================
import os, re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://www.lootdeep.com'
IDIOMAS = ['pt', 'en', 'ru', 'es']
OG_LOCALE = {'pt': 'pt_BR', 'en': 'en_US', 'ru': 'ru_RU', 'es': 'es_ES'}
ROTULO = {'pt': 'Idioma', 'en': 'Language', 'ru': 'Язык', 'es': 'Idioma'}
PAGINAS = ['index.html', 'teams.html', 'guias.html', 'manual-jogador.html', 'manual-coach.html', 'manual-eqty.html', 'privacidade.html', 'termos.html']
# o blog (3.10.6): a lista e a página do post novo saem do tools/blog.py, e cada post é uma página (blog/<slug>.html) listada no
# retrato blog/posts.json da última geração. Sem o blog gerado, nada disto entra.
BLOG = ['blog/index.html', 'blog/ler.html']
# as páginas legais mudam pouco: no sitemap vão mensais, com prioridade baixa e a data da "Versão de dd/mm/aaaa" da página
LEGAIS = {'privacidade.html', 'termos.html'}


def gravar(arq, conteudo):
    """Grava em LF (newline='\\n', também no Windows) e SÓ quando muda: rodar de novo sem mudança na rota não toca em nenhum arquivo
    (nem a data de modificação), e o git, o VS Code e o GitHub Desktop do founder não mostram as páginas como modificadas (3.10.9)."""
    try:
        with open(arq, encoding='utf-8', newline='') as f:
            if f.read() == conteudo:
                return False
    except FileNotFoundError:
        pass
    with open(arq, 'w', encoding='utf-8', newline='\n') as f:
        f.write(conteudo)
    return True


# 3.10.9: o que este script (e o tools/blog.py) muda fica em memória até o fim do rodar() e só então vai ao disco, e só o que mudou.
# Sem isso o blog.py gravava a página crua e este script a regravava com o seletor e o hreflang: o conteúdo final ficava igual, mas
# cada execução regravava as páginas (a data de modificação mudava e o PC do founder as mostrava como modificadas).
# 🔒 3.10.10: a chave é o caminho NORMALIZADO (os.path.normpath). No Windows, os.path.join(pasta, 'index.html') dá
# C:\...\blog\index.html e os.path.join(RAIZ, 'blog/index.html') dá C:\...\blog/index.html: o mesmo arquivo, chaves diferentes.
# Sem isto, no PC do founder (3.10.9) as páginas do blog que o blog.py pôs aqui não eram achadas (nem seletor, nem cabeçalho, nem
# sitemap). No Linux as duas chaves são iguais, por isso a bancada passava. Toda chave entra e é lida por arquivo().
PENDENTES = {}


def arquivo(*partes):
    """o caminho de um arquivo do site, sempre normalizado (a mesma chave no Windows e no Linux, com '/' ou sem)"""
    return os.path.normpath(os.path.join(*partes))


def existe(arq):
    arq = arquivo(arq)
    return arq in PENDENTES or os.path.exists(arq)


def ler_texto(arq):
    arq = arquivo(arq)
    if arq in PENDENTES:
        return PENDENTES[arq]
    with open(arq, encoding='utf-8', newline='') as f:
        return f.read().replace('\r\n', '\n')


def por(arq, conteudo):
    """a escrita adiada: vale para quem ler depois (ler_texto) e vai ao disco no descarregar() (gravar com a mesma chave normalizada)"""
    PENDENTES[arquivo(arq)] = conteudo


def descarregar():
    """grava o que mudou (gravar: só o que mudou, em LF) e devolve quantos arquivos foram ao disco"""
    n = sum(1 for arq, s in sorted(PENDENTES.items()) if gravar(arq, s))
    PENDENTES.clear()
    return n


def caminho(lang, pagina):
    """A URL pública da página naquele idioma (o index é a pasta, também numa subpasta: blog/index.html → /blog/)."""
    base = '/' if lang == 'pt' else f'/{lang}/'
    if pagina == 'index.html':
        return base
    if pagina.endswith('/index.html'):
        return base + pagina[:-len('index.html')]
    return base + pagina


def posts_do_blog():
    """Os posts da última geração do blog (blog/posts.json): [(pagina, data AAAA-MM-DD da landing)]."""
    arq = arquivo(RAIZ, 'blog', 'posts.json')
    if not existe(arq):
        return []
    import json
    return [(f"blog/{p['slug']}.html", str(p['sai_em'])[:10]) for p in json.loads(ler_texto(arq)).get('posts', [])]


def paginas():
    """Todas as páginas que a fiação cobre: as de sempre e, com o blog gerado, a lista, a do post novo e cada post."""
    blog = [b for b in BLOG if existe(arquivo(RAIZ, b))]
    return PAGINAS + blog + [p for p, _ in posts_do_blog() if existe(arquivo(RAIZ, p))]


def bloco(nome, conteudo):
    return f'<!-- idiomas:{nome} -->{conteudo}<!-- /idiomas:{nome} -->'


def trocar_bloco(s, nome, conteudo, ancora_antes):
    """Põe (ou atualiza) o bloco marcado; na primeira vez entra logo antes de `ancora_antes`."""
    novo = bloco(nome, conteudo)
    padrao = re.compile(rf'<!-- idiomas:{nome} -->[\s\S]*?<!-- /idiomas:{nome} -->')
    if padrao.search(s):
        return padrao.sub(lambda _: novo, s, count=1)
    i = s.index(ancora_antes)
    return s[:i] + novo + '\n  ' + s[i:]


CSS_SELETOR = (
    '.idiomas{display:flex;align-items:center;gap:2px;padding:2px;border-radius:8px;border:1px solid rgba(255,255,255,.08);'
    'font-family:\'Geist Mono\',ui-monospace,monospace;font-size:11px;letter-spacing:.04em;flex-shrink:0}'
    '.idiomas a{display:inline-flex;align-items:center;justify-content:center;min-width:28px;height:24px;padding:0 6px;'
    'border-radius:6px;color:#80858C;text-decoration:none;transition:color .15s,background .15s}'
    '.idiomas a:hover{color:#EDEEF0}'
    '.idiomas a[aria-current="true"]{color:#EDEEF0;background:rgba(255,255,255,.08)}'
    # no celular o seletor vira um botão só (o idioma atual) que abre a lista: o menu não tem largura para os quatro
    '.idiomas-m{display:none;position:relative;flex-shrink:0;font-family:\'Geist Mono\',ui-monospace,monospace;font-size:12px}'
    '.idiomas-m summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;gap:6px;height:32px;padding:0 10px;'
    'border-radius:8px;border:1px solid rgba(255,255,255,.1);color:#EDEEF0}'
    '.idiomas-m summary::-webkit-details-marker{display:none}'
    '.idiomas-m summary::after{content:"";width:6px;height:6px;border-right:1.5px solid #80858C;border-bottom:1.5px solid #80858C;transform:translateY(-2px) rotate(45deg)}'
    '.idiomas-m[open] summary::after{transform:translateY(1px) rotate(225deg)}'
    '.idiomas-m .lista{position:absolute;top:calc(100% + 6px);right:0;min-width:120px;display:flex;flex-direction:column;padding:4px;'
    'border-radius:10px;border:1px solid rgba(255,255,255,.1);background:#0B0C0D;box-shadow:0 12px 32px rgba(0,0,0,.6);z-index:30}'
    '.idiomas-m .lista a{display:flex;justify-content:space-between;gap:12px;padding:8px 10px;border-radius:6px;color:#80858C;text-decoration:none}'
    '.idiomas-m .lista a[aria-current="true"]{color:#EDEEF0;background:rgba(255,255,255,.06)}'
    '.nav .btn{white-space:nowrap}'
    '@media (max-width:640px){.idiomas{display:none}.idiomas-m{display:block}}'
)

NOME = {'pt': 'Português', 'en': 'English', 'ru': 'Русский', 'es': 'Español'}

# fecha a lista do celular ao tocar fora dela
JS_FECHAR = ("document.addEventListener('click',function(e){var d=document.querySelector('details.idiomas-m[open]');"
             "if(d&&!d.contains(e.target))d.removeAttribute('open')});")

# a escolha no seletor vale para as próximas visitas (e desliga a ida automática)
JS_ESCOLHA = "try{localStorage.setItem('loot_idioma',this.dataset.idioma)}catch(e){}"

# 🔒 Só nas páginas em português. Vai ao idioma do navegador UMA vez: quem já escolheu no seletor fica onde escolheu,
#    robô de busca nunca é redirecionado (o português tem de continuar indexado), e português no navegador fica.
JS_PRIMEIRA_VISITA = (
    "(function(){try{if(localStorage.getItem('loot_idioma'))return}catch(e){return}"
    "if(/bot|crawl|spider|slurp|lighthouse|headless/i.test(navigator.userAgent)||navigator.webdriver)return;"
    "var ls=navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language||''];"
    "for(var i=0;i<ls.length;i++){var b=String(ls[i]).toLowerCase().split('-')[0];if(b==='pt')return;"
    "if(b==='en'||b==='ru'||b==='es'){try{localStorage.setItem('loot_idioma',b)}catch(e){}"
    "location.replace('/'+b+location.pathname+location.search+location.hash);return}}"
    # nenhum dos quatro no navegador (alemão, francês...): o inglês serve melhor que o português
    "try{localStorage.setItem('loot_idioma','en')}catch(e){}location.replace('/en'+location.pathname+location.search+location.hash)})();"
)


ATUAL = ' aria-current="true"'


def seletor(lang, pagina):
    links = ''.join(
        f'<a href="{caminho(l, pagina)}" hreflang="{l}" lang="{l}" data-idioma="{l}"'
        f'{ATUAL if l == lang else ""} onclick="{JS_ESCOLHA}">{l.upper()}</a>'
        for l in IDIOMAS
    )
    lista = ''.join(
        f'<a href="{caminho(l, pagina)}" hreflang="{l}" lang="{l}" data-idioma="{l}"'
        f'{ATUAL if l == lang else ""} onclick="{JS_ESCOLHA}">{NOME[l]}<span>{l.upper()}</span></a>'
        for l in IDIOMAS
    )
    return (f'<div class="idiomas" role="group" aria-label="{ROTULO[lang]}">{links}</div>'
            f'<details class="idiomas-m"><summary aria-label="{ROTULO[lang]}">{lang.upper()}</summary>'
            f'<div class="lista">{lista}</div></details>')


def cabecalho(lang, pagina, indexavel):
    partes = []
    if indexavel:
        # 🔒 os manuais e o guia são `noindex` por decisão (09/2026): sem canonical nem hreflang, e fora do sitemap
        partes.append(f'<link rel="canonical" href="{SITE}{caminho(lang, pagina)}" />')
        partes += [f'<link rel="alternate" hreflang="{l}" href="{SITE}{caminho(l, pagina)}" />' for l in IDIOMAS]
        partes.append(f'<link rel="alternate" hreflang="x-default" href="{SITE}{caminho("pt", pagina)}" />')
    if lang == 'ru':
        # a Pathway Gothic One não tem cirílico: a Oswald entra só para as letras russas dos títulos
        partes.append('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Oswald:wght@400&amp;display=swap" />')
    partes.append(f'<style>{CSS_SELETOR}</style>')
    partes.append(f'<script>{JS_FECHAR}</script>')
    if lang == 'pt':
        partes.append(f'<script>{JS_PRIMEIRA_VISITA}</script>')
    return '\n  '.join(partes)


def processar_pagina(lang, pagina):
    arq = arquivo(RAIZ, pagina) if lang == 'pt' else arquivo(RAIZ, lang, pagina)
    s = ler_texto(arq)
    indexavel = 'noindex' not in s
    # o canonical antigo (fora do bloco) sai: quem manda é o do bloco
    if '<!-- idiomas:cabecalho -->' not in s:
        s = re.sub(r'\n[ \t]*<link rel="canonical"[^>]*>', '', s)
    s = re.sub(r'(<meta property="og:url" content=")[^"]*(")', rf'\g<1>{SITE}{caminho(lang, pagina)}\g<2>', s)
    s = re.sub(r'(<meta property="og:locale" content=")[^"]*(")', rf'\g<1>{OG_LOCALE[lang]}\g<2>', s)
    s = trocar_bloco(s, 'cabecalho', cabecalho(lang, pagina, indexavel), '</head>')
    # o seletor: onde já estiver, só se atualiza (as páginas legais o têm no `header.topo`, não no menu); na primeira
    # vez entra no menu, logo antes do botão de entrar/falar (o último item do menu)
    if '<!-- idiomas:seletor -->' in s:
        s = re.sub(r'<!-- idiomas:seletor -->[\s\S]*?<!-- /idiomas:seletor -->', lambda _: bloco('seletor', seletor(lang, pagina)), s, count=1)
    else:
        nav = re.search(r'<nav class="nav"[\s\S]*?</nav>', s).group(0)
        ultimo = list(re.finditer(r'\n(\s*)<a class="btn', nav))[-1]
        nav_novo = nav[:ultimo.start()] + '\n' + ultimo.group(1) + bloco('seletor', seletor(lang, pagina)) + nav[ultimo.start():]
        s = s.replace(nav, nav_novo)
    if lang != 'pt':
        s = s.replace('"./assets/', '"/assets/')
    if lang == 'ru':
        s = s.replace("'Pathway Gothic One', sans-serif", "'Pathway Gothic One', 'Oswald', sans-serif")
    por(arq, s)


def processar_simulador(lang):
    """O simulador de cada idioma: o mesmo motor (/sim/dc.js), as telas traduzidas da pasta do idioma."""
    orig = ler_texto(arquivo(RAIZ, 'sim', 'index.html'))
    s = orig.replace('<html lang="pt-BR">', f'<html lang="{lang}">')
    s = s.replace("window.DC_BASE = '/sim/';", f"window.DC_BASE = '/{lang}/sim/';")
    titulo = {'en': 'Loot simulator', 'ru': 'Симулятор Loot', 'es': 'Simulador de Loot'}[lang]
    s = s.replace('<title>Simulador do Loot</title>', f'<title>{titulo}</title>')
    por(arquivo(RAIZ, lang, 'sim', 'index.html'), s)
    if lang == 'ru':
        for nome in os.listdir(os.path.join(RAIZ, 'ru', 'sim')):
            if nome.endswith('.dc.html'):
                p = arquivo(RAIZ, 'ru', 'sim', nome)
                t = ler_texto(p)
                t = t.replace("'Pathway Gothic One', sans-serif", "'Pathway Gothic One', 'Oswald', sans-serif")
                # 🔒 só uma vez: rodar de novo não pode empilhar outra Oswald no link das fontes (empilhou 5 até 18/11/2026)
                if 'family=Oswald' not in t:
                    t = t.replace('family=Pathway+Gothic+One&amp;', 'family=Pathway+Gothic+One&amp;family=Oswald:wght@400&amp;')
                t = re.sub(r'(family=Oswald:wght@400&amp;)+', r'\1', t)
                por(p, t)


def sitemap():
    urls = []
    datas_dos_posts = dict(posts_do_blog())
    for pagina in [p for p in paginas() if 'noindex' not in ler_texto(arquivo(RAIZ, p))]:
        alternativas = ''.join(
            f'\n    <xhtml:link rel="alternate" hreflang="{l}" href="{SITE}{caminho(l, pagina)}" />' for l in IDIOMAS
        ) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{caminho("pt", pagina)}" />'
        if pagina in LEGAIS:
            versao = re.search(r'Versão de (\d{2})/(\d{2})/(\d{4})', ler_texto(arquivo(RAIZ, pagina)))
            if not versao:
                raise SystemExit(f'{pagina}: sem a linha "Versão de dd/mm/aaaa" (é dela que sai o lastmod do sitemap)')
            extra = f'\n    <lastmod>{versao.group(3)}-{versao.group(2)}-{versao.group(1)}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.3</priority>'
        elif pagina in datas_dos_posts:
            # o post do blog: a data em que saiu na landing
            extra = f'\n    <lastmod>{datas_dos_posts[pagina]}</lastmod>\n    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>'
        elif pagina == 'blog/index.html':
            extra = '\n    <changefreq>weekly</changefreq>\n    <priority>0.7</priority>'
        else:
            extra = f'\n    <changefreq>weekly</changefreq>\n    <priority>{"1.0" if pagina == "index.html" else "0.6"}</priority>'
        for l in IDIOMAS:
            urls.append(f'  <url>\n    <loc>{SITE}{caminho(l, pagina)}</loc>{alternativas}{extra}\n  </url>')
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
           + '\n'.join(urls) + '\n</urlset>\n')
    por(arquivo(RAIZ, 'sitemap.xml'), xml)


def rodar():
    for lang in IDIOMAS:
        for pagina in paginas():
            processar_pagina(lang, pagina)
        if lang != 'pt':
            processar_simulador(lang)
    # a reserva de fonte do css dos manuais vale para todos (sem a Oswald carregada, nada muda fora do russo)
    css = arquivo(RAIZ, 'assets', 'docs.css')
    c = ler_texto(css)
    if "'Oswald'" not in c:
        por(css, c.replace("'Pathway Gothic One', sans-serif", "'Pathway Gothic One', 'Oswald', sans-serif"))
    sitemap()
    return descarregar()


if __name__ == '__main__':
    rodar()
    print('ok')
