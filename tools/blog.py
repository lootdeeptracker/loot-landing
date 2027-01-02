#!/usr/bin/env python3
# ============================================================================
# O BLOG DA LANDING (3.10.6; founder, 25/12/2026 23h08). A versão CURTA e pública dos estudos do Loot que o founder levou à
# landing no /admin do Loot (a ideia principal, 1 gráfico estático e a chamada para o Loot), nos 4 idiomas. A versão completa fica no Loot.
#
# Este script GERA o HTML estático do blog (o que o Google lê) a partir da rota pública do app (GET /api/public/blog, só a versão curta):
#   - /blog/ e /<idioma>/blog/ (a lista), /blog/<slug>.html e /<idioma>/blog/<slug>.html (cada post), /blog/ler.html (a página que mostra
#     o post que entrou DEPOIS da última geração, pelo navegador; noindex), /blog/img/ (o gráfico de cada post, baixado uma vez) e
#     /blog/posts.json (o retrato desta geração: a reserva da página quando a rota não responde);
#   - o link "Blog" no rodapé e no menu da página principal e do Loot Teams, só quando há post;
#   - e roda o tools/idiomas.py no fim (seletor de idioma, canonical, hreflang e o sitemap com o blog e cada post).
# Uso (na raiz do repositório):
#   python3 tools/blog.py                       lê https://app.lootdeep.com/api/public/blog
#   python3 tools/blog.py --de arquivo.json     lê um JSON no formato da rota (a imagem continua vindo da rota)
#   python3 tools/blog.py --app http://…        outro endereço do app (o teste: tools/teste_blog.py sobe um app de mentira)
# 🔒 A rota não respondeu ou respondeu fora do contrato: o script PARA sem mexer em nada (a landing fica com a geração anterior).
# 🔒 Post que saiu da rota (despublicado no Loot, desligado no /admin): a página e a imagem dele saem nesta geração.
# 🔒 Entre uma geração e outra, o navegador completa: a lista lê a rota (o post novo aparece, o que saiu some) e o post que saiu do ar
#    mostra "saiu do ar" (assets/loot-blog.js). Rodar este script de novo deixa o HTML estático igual à rota.
# 🔒 O texto de cada post vem do Loot (o founder escreve no /admin; as travas do banco recusam "sorte", ferramenta de terceiro e qualquer
#    frase dizendo que os números vêm dos usuários do Loot). Os textos fixos do blog (abaixo, em TEXTOS) são deste arquivo, nos 4 idiomas.
# ============================================================================
import datetime, hashlib, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'tools'))
import idiomas  # noqa: E402  (o mesmo script da fiação dos idiomas: roda no fim)

SITE = 'https://www.lootdeep.com'
APP = 'https://app.lootdeep.com'          # os links da chamada (sempre o app de verdade)
FONTE = APP                               # de onde lê a rota e a imagem (o teste troca: --app)
IDIOMAS = ['pt', 'en', 'es', 'ru']
SLUG = re.compile(r'[a-z0-9][a-z0-9-]{2,80}')   # sempre fullmatch (o $ do re aceita um \n no fim)
# só "Loot" na landing, inclusive no endereço (founder 27/12; revisão de 28/12): o slug vira URL, utm_campaign e o link "Já tenho conta".
# O app e o banco já barram; aqui é a última trava. A palavra vai partida para este arquivo não citar o nome interno.
NOME_INTERNO = re.compile('man' + 'tis|' + 'ман' + 'тис', re.I)
VERSAO = re.compile(r'[0-9a-f]{16,64}')   # sempre fullmatch
EXT = {'image/png': 'png', 'image/jpeg': 'jpg', 'image/webp': 'webp'}
# (3.10.16) sem utm_medium no HTML: a origem do leitor (o domínio do referrer, 'landing', 'utm.<fonte>' ou 'direto') só o navegador sabe,
# e o assets/loot-blog-utm.js a põe em todo link do post para o app; sem JavaScript, o app mostra 'não informada'
UTM = 'utm_source=blog&utm_campaign='
# (3.10.12, founder 01/01/2027) o rodapé do blog é o da home do idioma: no Contato, o Instagram e o Discord da comunidade, cada um com o ícone
INSTAGRAM = 'https://www.instagram.com/loot.deep/'
DISCORD = 'https://discord.gg/5tpqQ5s8gQ'
FUSO_DA_DATA = datetime.timezone(datetime.timedelta(hours=-3))   # a data do HTML estático no fuso do founder; o navegador refaz no fuso de quem lê

TEXTOS = {
    'pt': {
        'html_lang': 'pt-BR', 'titulo': 'Blog do Loot: estudos e insights de poker',
        'descricao': 'A ideia principal dos estudos do Loot sobre torneios, amostra, seleção e banca, em poucas linhas e um gráfico. O estudo completo fica dentro do Loot.',
        'rot': 'Blog', 'h1': 'Estudos e insights', 'intro': 'A ideia principal de cada estudo, em poucas linhas e um gráfico. O estudo completo fica dentro do Loot.',
        'vazio': 'Os primeiros estudos saem em breve.', 'falhou': 'Não deu para carregar este post agora. Tente de novo em alguns minutos.',
        'saiu': 'Este post saiu do ar.', 'ler': 'Ler', 'voltar': 'Todos os posts', 'menu_blog': 'Blog',
        'cta_titulo': 'A versão completa está no Loot', 'cta_texto': 'Lá dentro você lê o post inteiro, com o raciocínio e as ressalvas, e leva para o seu jogo.',
        'cta_texto_lista': 'Aqui fica a versão curta. A completa, com o raciocínio e as ressalvas, está dentro do Loot.',
        'cta_conta': 'Já tenho conta: ler no Loot', 'carregando': 'Carregando…',
        'cta_cadastro': 'Cadastre-se no Loot e veja o post completo', 'cta_cadastro_lista': 'Cadastre-se no Loot e veja os estudos completos',
        'tipos': {'estudo': 'Estudo', 'dica': 'Dica', 'noticia': 'Notícia', 'serie': 'Série'},
        'meses': ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'],
        'data': '{d} de {m} de {a}', 'intl': 'pt-BR',
    },
    'en': {
        'html_lang': 'en', 'titulo': 'Loot blog: poker studies and insights',
        'descricao': 'The main idea of Loot studies on tournaments, sample size, game selection and bankroll, in a few lines and one chart. The full study lives inside Loot.',
        'rot': 'Blog', 'h1': 'Studies and insights', 'intro': 'The main idea of each study, in a few lines and one chart. The full study lives inside Loot.',
        'vazio': 'The first studies are coming soon.', 'falhou': "This post couldn't load right now. Try again in a few minutes.",
        'saiu': 'This post is no longer available.', 'ler': 'Read', 'voltar': 'All posts', 'menu_blog': 'Blog',
        'cta_titulo': 'The full version is in Loot', 'cta_texto': 'Inside, you read the whole post, with the reasoning and the caveats, and take it to your game.',
        'cta_texto_lista': 'This is the short version. The full one, with the reasoning and the caveats, lives inside Loot.',
        'cta_conta': 'I have an account: read in Loot', 'carregando': 'Loading…',
        'cta_cadastro': 'Sign up for Loot and read the full post', 'cta_cadastro_lista': 'Sign up for Loot and read the full studies',
        'tipos': {'estudo': 'Study', 'dica': 'Tip', 'noticia': 'News', 'serie': 'Series'},
        'meses': ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
        'data': '{m} {d}, {a}', 'intl': 'en-US',
    },
    'es': {
        'html_lang': 'es', 'titulo': 'Blog de Loot: estudios e ideas de póker',
        'descricao': 'La idea principal de los estudios de Loot sobre torneos, muestra, selección y banca, en pocas líneas y un gráfico. El estudio completo está dentro de Loot.',
        'rot': 'Blog', 'h1': 'Estudios e ideas', 'intro': 'La idea principal de cada estudio, en pocas líneas y un gráfico. El estudio completo está dentro de Loot.',
        'vazio': 'Los primeros estudios salen pronto.', 'falhou': 'No se pudo cargar este post ahora. Vuelve a intentarlo en unos minutos.',
        'saiu': 'Este post ya no está disponible.', 'ler': 'Leer', 'voltar': 'Todos los posts', 'menu_blog': 'Blog',
        'cta_titulo': 'La versión completa está en Loot', 'cta_texto': 'Dentro lees el post entero, con el razonamiento y las salvedades, y lo llevas a tu juego.',
        'cta_texto_lista': 'Aquí está la versión corta. La completa, con el razonamiento y las salvedades, está dentro de Loot.',
        'cta_conta': 'Ya tengo cuenta: leer en Loot', 'carregando': 'Cargando…',
        'cta_cadastro': 'Regístrate en Loot y lee el post completo', 'cta_cadastro_lista': 'Regístrate en Loot y lee los estudios completos',
        'tipos': {'estudo': 'Estudio', 'dica': 'Consejo', 'noticia': 'Noticia', 'serie': 'Serie'},
        'meses': ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
        'data': '{d} de {m} de {a}', 'intl': 'es-ES',
    },
    'ru': {
        'html_lang': 'ru', 'titulo': 'Блог Loot: исследования и выводы о покере',
        'descricao': 'Главная мысль исследований Loot о турнирах, выборке, селекции и банкролле: несколько строк и один график. Полное исследование доступно внутри Loot.',
        'rot': 'Блог', 'h1': 'Исследования и выводы', 'intro': 'Главная мысль каждого исследования: несколько строк и один график. Полное исследование доступно внутри Loot.',
        'vazio': 'Первые исследования скоро появятся.', 'falhou': 'Сейчас не удалось загрузить этот пост. Попробуйте ещё раз через несколько минут.',
        'saiu': 'Этот пост больше недоступен.', 'ler': 'Читать', 'voltar': 'Все посты', 'menu_blog': 'Блог',
        'cta_titulo': 'Полная версия в Loot', 'cta_texto': 'Внутри весь пост целиком, с рассуждением и оговорками, чтобы применить его в своей игре.',
        'cta_texto_lista': 'Здесь короткая версия. Полная, с рассуждением и оговорками, находится внутри Loot.',
        'cta_conta': 'У меня есть аккаунт: читать в Loot', 'carregando': 'Загрузка…',
        'cta_cadastro': 'Зарегистрируйтесь в Loot и прочитайте пост целиком', 'cta_cadastro_lista': 'Зарегистрируйтесь в Loot и читайте исследования целиком',
        'tipos': {'estudo': 'Исследование', 'dica': 'Совет', 'noticia': 'Новость', 'serie': 'Серия'},
        'meses': ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'],
        'data': '{d} {m} {a} г.', 'intl': 'ru-RU',
    },
}
E = lambda s: html.escape(str(s), quote=True)


por = idiomas.por  # a escrita adiada do idiomas.py: tudo vai ao disco no fim, só o que mudou e sempre em LF (uma régua só)


# ── a leitura e a conferência (a mesma régua de lib/publico/blog.ts do app) ──────────────────────────────────────────────────
def texto_ok(v, mn, mx):
    return isinstance(v, str) and mn <= len(v.strip()) <= mx


IMG_URL = re.compile(r'/api/public/blog/imagem/([a-z0-9-]+)/(pt|en|es|ru)\?v=([0-9a-f]{16,64})')   # fullmatch no caminho?consulta


def caminho_da_imagem(url):
    """o caminho e a consulta da URL da imagem (o host não conta: a imagem vem sempre do app de onde a rota foi lida)"""
    url = str(url)
    if any(ord(c) < 33 or ord(c) == 127 for c in url):   # o urlsplit descarta \t e \n em silêncio: aqui é recusa
        return None
    u = urllib.parse.urlsplit(url)
    return IMG_URL.fullmatch(f'{u.path}?{u.query}') if not u.fragment else None


def post_ok(p):
    """Um post da rota (3.10.6, segunda leva: uma imagem por idioma, já com a reserva do PT resolvida pelo app; null = só texto)."""
    if not isinstance(p, dict) or not SLUG.fullmatch(str(p.get('slug', ''))) or p.get('tipo') not in ('estudo', 'dica', 'noticia', 'serie'):
        return False
    if NOME_INTERNO.search(str(p['slug'])):
        return False
    try:
        datetime.datetime.fromisoformat(str(p.get('sai_em', '')).replace('Z', '+00:00'))
    except ValueError:
        return False
    imgs, tx = p.get('imagens'), p.get('textos') or {}
    if not isinstance(imgs, dict):
        return False
    for i in IDIOMAS:
        img, t = imgs.get(i), tx.get(i)
        if not isinstance(t, dict) or not texto_ok(t.get('titulo'), 3, 120) or not texto_ok(t.get('ideia'), 20, 900):
            return False
        if t.get('alt') is not None and not texto_ok(t.get('alt'), 3, 300):
            return False
        if img is not None:
            m = caminho_da_imagem(img.get('url', '')) if isinstance(img, dict) else None
            # só o caminho conta: a imagem é baixada SEMPRE do app de onde a rota foi lida (FONTE), qualquer que seja o host que a rota
            # escreveu (3.10.9: o endereço público do app no servidor pode não ser o mesmo que o script usa; antes o post era ignorado)
            if not m or m.group(1) != p['slug'] or not t.get('alt'):
                return False
    return True


def ler_posts(argv):
    if '--de' in argv:
        bruto = json.load(open(argv[argv.index('--de') + 1], encoding='utf-8'))
    else:
        # ?t=: a CDN guarda a lista por 5 minutos e ainda serve a velha enquanto refaz; rodar o script lê a de agora (3.10.9)
        req = urllib.request.Request(FONTE + f'/api/public/blog?t={int(time.time())}', headers={'User-Agent': 'loot-landing-blog/1', 'Accept': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as r:
            if r.status != 200:
                raise SystemExit(f'a rota respondeu {r.status}: nada mudou')
            bruto = json.loads(r.read().decode('utf-8'))
    if not isinstance(bruto, dict) or not isinstance(bruto.get('posts'), list):
        raise SystemExit('a resposta da rota está fora do contrato: nada mudou')
    posts, vistos = [], set()
    for p in bruto['posts']:
        if post_ok(p) and p['slug'] not in vistos:
            vistos.add(p['slug'])
            imagens = {}
            for i in IDIOMAS:
                img = p['imagens'].get(i)
                if img is None:
                    imagens[i] = None
                    continue
                m = caminho_da_imagem(img['url'])
                imagens[i] = {'url': FONTE + m.group(0), 'dona': m.group(2), 'versao': m.group(3), 'largura': img.get('largura'), 'altura': img.get('altura')}
            posts.append({'slug': p['slug'], 'tipo': p['tipo'], 'sai_em': p['sai_em'], 'imagens': imagens,
                          'textos': {i: {'titulo': p['textos'][i]['titulo'].strip(), 'ideia': p['textos'][i]['ideia'].strip(),
                                         'alt': (p['textos'][i].get('alt') or '').strip() or None} for i in IDIOMAS}})
        else:
            print(f'  ignorado (fora do contrato): {str(p.get("slug") if isinstance(p, dict) else p)[:60]}')
    posts.sort(key=lambda p: (p['sai_em'], p['slug']), reverse=True)
    return posts


ASSINATURAS = {'png': b'\x89PNG\r\n\x1a\n', 'jpg': b'\xff\xd8\xff', 'webp': b'RIFF'}


def baixar_imagem(slug, img):
    """O gráfico em /blog/img/<slug>-<idioma da imagem>-<versão>.<ext> (baixado uma vez; a versão muda quando a imagem muda)."""
    nome_base = f"{slug}-{img['dona']}-{img['versao'][:16]}"
    pasta = os.path.join(RAIZ, 'blog', 'img')
    os.makedirs(pasta, exist_ok=True)
    for ext in ASSINATURAS:
        if os.path.exists(os.path.join(pasta, f'{nome_base}.{ext}')):
            return f'{nome_base}.{ext}'
    req = urllib.request.Request(img['url'], headers={'User-Agent': 'loot-landing-blog/1'})
    with urllib.request.urlopen(req, timeout=30) as r:
        dados, tipo = r.read(), r.headers.get('Content-Type', '')
    ext = next((e for e, a in ASSINATURAS.items() if dados.startswith(a) and (e != 'webp' or dados[8:12] == b'WEBP')), None)
    if not ext or (tipo and EXT.get(tipo.split(';')[0].strip()) not in (None, ext)) or len(dados) > 5 * 1024 * 1024:
        raise SystemExit(f"a imagem de {slug} ({img['dona']}) não é PNG/JPG/WebP de até 5 MB: nada mudou")
    nome = f'{nome_base}.{ext}'
    open(os.path.join(pasta, nome), 'wb').write(dados)
    return nome


# ── as peças da página (o menu, o rodapé e o aviso de cookies saem do index.html do idioma: ficam iguais aos da landing) ─────────
def home(l):
    return '/' if l == 'pt' else f'/{l}/'


def url_blog(l):
    return home(l) + 'blog/'


def ler_index(l):
    return idiomas.ler_texto(idiomas.arquivo(RAIZ, 'index.html' if l == 'pt' else f'{l}/index.html'))


def pecas(l):
    s = ler_index(l)
    # (3.10.11, founder 30/12) o menu da home do idioma inteiro: os mesmos itens, com as âncoras levando às seções da home do
    # idioma (/#produto, /en/#produto...), e o "Blog" no fim como a página atual (o link da home, se já houver, sai antes)
    nav = re.search(r'<nav class="nav"[\s\S]*?</nav>', s).group(0)
    nav = re.sub(r'<!-- blog:link -->[\s\S]*?<!-- /blog:link -->', '', nav)
    nav = nav.replace('href="#topo"', f'href="{home(l)}"').replace('href="#', f'href="{home(l)}#')
    t = TEXTOS[l]
    atual = f'<a class="lnk" href="{url_blog(l)}" aria-current="page">{E(t["menu_blog"])}</a>'
    nav = re.sub(r'(<div class="nav-links">[\s\S]*?)(</div>)', lambda m: m.group(1) + atual + m.group(2), nav, count=1)
    rodape = re.search(r'<footer>[\s\S]*?</footer>', s).group(0)
    rodape = re.sub(r'href="#', f'href="{home(l)}#', rodape)
    rodape = re.sub(r'<!-- blog:link -->[\s\S]*?<!-- /blog:link -->', '', rodape)
    # 🔒 (3.10.12) o rodapé sem o Instagram ou o Discord (com o ícone) não vai ao blog: o main confere antes de mexer em qualquer arquivo
    for url in (INSTAGRAM, DISCORD):
        if not re.search(r'<a class="lnk" href="' + re.escape(url) + r'" target="_blank" rel="noopener"[^>]*><svg [^>]*aria-hidden="true"', rodape):
            raise SystemExit(f'o rodapé do {"index.html" if l == "pt" else l + "/index.html"} está sem o link {url} com o ícone: nada mudou')
    cookies = re.search(r'<div id="cookies"[\s\S]*?</div>\s*</div>', s).group(0)
    pular = re.search(r'<a class="pular"[^>]*>[^<]*</a>', s).group(0)
    return nav, rodape, cookies, pular


def data_longa(l, iso):
    d = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00')).astimezone(FUSO_DA_DATA)
    t = TEXTOS[l]
    return t['data'].format(d=d.day, m=t['meses'][d.month - 1], a=d.year)


def paragrafos(txt):
    return ''.join(f'<p>{E(" ".join(p.split()))}</p>' for p in re.split(r'\n\s*\n', txt.strip()) if p.strip())


def resumo(txt, n=155):
    t = ' '.join(txt.split())
    return t if len(t) <= n else t[:n - 1].rsplit(' ', 1)[0] + '…'


def link_do_loot(slug):
    # a porta do app (/api/public/blog/abrir): o endereço que a landing mostra não diz o nome interno (founder 27/12: só "Loot")
    return f'{APP}/api/public/blog/abrir/{slug}?{UTM}{slug[:40]}' if slug else f'{APP}/api/public/blog/abrir?{UTM}blog'


def volta_do_post(slug):
    """Depois do cadastro, o post completo no Loot: a porta do app (/api/public/blog/abrir[/slug]) leva ao post no Espaço do Loot.
    Só caminho interno (o app confere de novo: lib/services/player/voltaDoCadastro.ts)."""
    return f'/api/public/blog/abrir/{slug}' if slug else '/api/public/blog/abrir'


def link_do_cadastro(campanha, slug=None):
    return f"{APP}/player-signup?{UTM}{campanha[:40]}&volta={urllib.parse.quote(volta_do_post(slug), safe='/')}"


def cabeca(l, titulo, descricao, pagina, og_imagem, tipo_og='website', noindex=False, extra=''):
    t = TEXTOS[l]
    url = SITE + (home(l) + pagina if not pagina.endswith('index.html') else home(l) + pagina[:-len('index.html')])
    ru = ''
    if l == 'ru':
        # a Pathway Gothic One não tem cirílico: a Oswald entra nos títulos, como no index.html em russo
        ru = ('\n  <style>:root{--fonte-dp:\'Oswald\',\'Pathway Gothic One\',\'Arial Narrow\',sans-serif}.dp,.rot{font-weight:300;letter-spacing:.01em}'
              '.blog-topo h1{font-size:clamp(38px,5.6vw,66px)}.blog-post h1{font-size:clamp(32px,4.8vw,54px);line-height:1.05}.blog-chamada h2{font-size:clamp(26px,3.4vw,36px)}</style>')
    fontes = 'family=Inter:opsz,wght@14..32,300..700&amp;family=Pathway+Gothic+One&amp;' + ('family=Oswald:wght@300&amp;' if l == 'ru' else '') + 'family=Geist+Mono:wght@400;500&amp;display=swap'
    return f'''<!DOCTYPE html>
<html lang="{t['html_lang']}">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{E(titulo)}</title>
  <meta name="description" content="{E(descricao)}" />
  <meta name="robots" content="{'noindex, follow' if noindex else 'index, follow, max-image-preview:large'}" />
  <meta name="author" content="Loot Analytics" />
  <meta name="theme-color" content="#050506" />
  <meta property="og:type" content="{tipo_og}" />
  <meta property="og:site_name" content="Loot" />
  <meta property="og:locale" content="pt_BR" />
  <meta property="og:url" content="{E(url)}" />
  <meta property="og:title" content="{E(titulo)}" />
  <meta property="og:description" content="{E(descricao)}" />
  <meta property="og:image" content="{E(og_imagem)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{E(titulo)}" />
  <meta name="twitter:description" content="{E(descricao)}" />
  <meta name="twitter:image" content="{E(og_imagem)}" />
  <link rel="icon" type="image/png" href="/assets/favicon.png?v=2" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?{fontes}" rel="stylesheet" />
  <link rel="stylesheet" href="/assets/blog.css" />{ru}{extra}
  <script>window.va=window.va||function(){{(window.vaq=window.vaq||[]).push(arguments);}};</script>
  <script defer src="/_vercel/insights/script.js"></script>
  <script defer src="/assets/loot-site.js"></script>
  <script defer src="/assets/loot-blog.js"></script>
  <script defer src="/assets/loot-blog-utm.js"></script>
</head>
<body>
'''


def textos_do_js(l, gerados):
    t = TEXTOS[l]
    return E(json.dumps({'l': l, 'intl': t['intl'], 'tipos': t['tipos'], 'ler': t['ler'], 'vazio': t['vazio'], 'falhou': t['falhou'], 'saiu': t['saiu'],
                         'voltar': t['voltar'], 'cta_titulo': t['cta_titulo'], 'cta_texto': t['cta_texto'], 'cta_conta': t['cta_conta'], 'carregando': t['carregando'],
                         'cadastro': t['cta_cadastro'], 'blog': url_blog(l), 'gerados': gerados}, ensure_ascii=False))


def chamada(l, slug=None):
    """A chamada para o Loot (founder 29/12): "Cadastre-se no Loot e veja o post completo" leva ao cadastro do Loot Player e, depois do
    cadastro, direto ao post completo (data-volta; o loot-site.js a mantém quando troca a utm); "Já tenho conta" leva ao post pela porta
    do app. A utm é a do blog (a da visita, quando houver, vale antes: loot-site.js). Na lista (sem slug): a campanha é "blog" e os dois
    links vão à lista dos estudos no Loot."""
    t = TEXTOS[l]
    campanha = (slug or 'blog')[:40]
    return f'''<section class="card blog-chamada">
          <h2 class="dp">{E(t['cta_titulo'])}</h2>
          <p>{E(t['cta_texto'] if slug else t['cta_texto_lista'])}</p>
          <div class="botoes">
            <a class="btn btn-pri" href="{E(link_do_cadastro(campanha, slug))}" data-acao="solicitar-acesso" data-utm="blog||{E(campanha)}" data-volta="{E(volta_do_post(slug))}" onclick="window.va&amp;&amp;window.va('event',{{name:'cta_solicitar_acesso'}})">{E(t['cta_cadastro'] if slug else t['cta_cadastro_lista'])}</a>
            <a class="btn btn-gh" href="{E(link_do_loot(slug))}">{E(t['cta_conta'])}</a>
          </div>
        </section>'''


def dimensoes(img):
    return f' width="{int(img["largura"])}" height="{int(img["altura"])}"' if img and img.get('largura') and img.get('altura') else ''


def corpo_do_post(l, p, img_src):
    """img_src None = post só de texto naquele idioma (sem a figura)."""
    t = TEXTOS[l]
    x = p['textos'][l]
    dim = dimensoes(p['imagens'][l])
    figura = f'<figure class="card blog-figura"><img src="{E(img_src)}" alt="{E(x["alt"] or "")}"{dim} loading="eager" decoding="async" /></figure>' if img_src else ''
    return f'''<p class="blog-meta"><span class="blog-tipo">{E(t['tipos'][p['tipo']])}</span><time datetime="{E(p['sai_em'])}">{E(data_longa(l, p['sai_em']))}</time></p>
        <h1 class="dp">{E(x['titulo'])}</h1>
        <div class="blog-ideia">{paragrafos(x['ideia'])}</div>
        {figura}
        {chamada(l, p['slug'])}'''


def fim(rodape, cookies):
    return f'''  {rodape}

  {cookies}
</body>
</html>
'''


def pagina_do_post(l, p, img, gerados):
    t = TEXTOS[l]
    x = p['textos'][l]
    img_abs = f'{SITE}/blog/img/{img}' if img else f'{SITE}/assets/og-player.png'
    nav, rodape, cookies, pular = pecas(l)
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'Article', 'headline': x['titulo'], 'description': resumo(x['ideia']),
                     'image': img_abs, 'datePublished': p['sai_em'], 'inLanguage': t['html_lang'],
                     'mainEntityOfPage': f"{SITE}{url_blog(l)}{p['slug']}.html",
                     'publisher': {'@type': 'Organization', 'name': 'Loot Analytics', 'url': SITE + '/', 'logo': SITE + '/assets/loot_green.png'}},
                    ensure_ascii=False).replace('</', '<\\/')
    extra = f'\n  <meta property="article:published_time" content="{E(p["sai_em"])}" />\n  <script type="application/ld+json">{ld}</script>'
    return (cabeca(l, f"{x['titulo']} · Loot", resumo(x['ideia']), f"blog/{p['slug']}.html", img_abs, 'article', extra=extra)
            + f'''  {pular}
  {nav}

  <main id="conteudo">
    <article class="blog-post">
      <div class="wrap" data-blog="post" data-slug="{E(p['slug'])}" data-imagem="{E(img or '')}" data-textos="{textos_do_js(l, gerados)}">
        <a class="blog-voltar" href="{url_blog(l)}">← {E(t['voltar'])}</a>
        <div data-blog-corpo>
        {corpo_do_post(l, p, '/blog/img/' + img if img else None)}
        </div>
      </div>
    </article>
  </main>

''' + fim(rodape, cookies))


def cartao(l, p, img):
    t = TEXTOS[l]
    x = p['textos'][l]
    primeiro = re.split(r'\n\s*\n', x['ideia'].strip())[0]
    capa = f'<img class="capa" src="/blog/img/{E(img)}" alt="{E(x["alt"] or "")}"{dimensoes(p["imagens"][l])} loading="lazy" decoding="async" />' if img else ''
    return f'''<li><a class="card blog-card" href="{url_blog(l)}{E(p['slug'])}.html">
            {capa}
            <div class="corpo">
              <p class="blog-meta"><span class="blog-tipo">{E(t['tipos'][p['tipo']])}</span><time datetime="{E(p['sai_em'])}">{E(data_longa(l, p['sai_em']))}</time></p>
              <h2>{E(x['titulo'])}</h2>
              <p class="resumo">{E(' '.join(primeiro.split()))}</p>
              <span class="ler">{E(t['ler'])} →</span>
            </div>
          </a></li>'''


def topo(l):
    t = TEXTOS[l]
    return f'''<header class="blog-topo">
      <div class="glow" style="left: 50%; top: 120px; width: min(1000px, 100vw); height: 420px; transform: translateX(-50%); background: radial-gradient(ellipse at center, rgba(62,187,195,.10), rgba(62,187,195,0) 70%)"></div>
      <div class="wrap">
        <span class="rot">{E(t['rot'])}</span>
        <h1 class="dp">{E(t['h1'])}</h1>
        <p>{E(t['intro'])}</p>
      </div>
    </header>'''


def pagina_da_lista(l, posts, imgs, gerados):
    t = TEXTOS[l]
    nav, rodape, cookies, pular = pecas(l)
    itens = '\n          '.join(cartao(l, p, imgs[p['slug']][l]) for p in posts)
    vazio = '' if posts else f'<p class="card blog-aviso" data-blog-aviso>{E(t["vazio"])}</p>'
    capa = next((imgs[p['slug']][l] for p in posts if imgs[p['slug']][l]), None)
    og = f'{SITE}/blog/img/{capa}' if capa else f'{SITE}/assets/og-player.png'
    return (cabeca(l, t['titulo'], t['descricao'], 'blog/index.html', og)
            + f'''  {pular}
  {nav}

  <main id="conteudo">
    {topo(l)}
    <section class="blog-lista" aria-label="{E(t['rot'])}">
      <div class="wrap" data-blog="lista" data-textos="{textos_do_js(l, gerados)}">
        <ul class="blog-grade" data-blog-grade>
          {itens}
        </ul>
        {vazio}
      </div>
    </section>
    <section class="blog-fim">
      <div class="wrap">{chamada(l)}</div>
    </section>
  </main>

''' + fim(rodape, cookies))


def pagina_ler(l, gerados):
    """O post que entrou na landing DEPOIS da última geração: o navegador desenha pela rota (noindex; a geração seguinte faz a página dele)."""
    t = TEXTOS[l]
    nav, rodape, cookies, pular = pecas(l)
    return (cabeca(l, t['titulo'], t['descricao'], 'blog/ler.html', f'{SITE}/assets/og-player.png', noindex=True)
            + f'''  {pular}
  {nav}

  <main id="conteudo">
    <article class="blog-post">
      <div class="wrap" data-blog="ler" data-textos="{textos_do_js(l, gerados)}">
        <a class="blog-voltar" href="{url_blog(l)}">← {E(t['voltar'])}</a>
        <div data-blog-corpo><p class="card blog-aviso">{E(t['carregando'])}</p></div>
        <noscript><p class="card blog-aviso">{E(t['falhou'])}</p></noscript>
      </div>
    </article>
  </main>

''' + fim(rodape, cookies))


# ── o link "Blog" na página principal e no Loot Teams (só com post) ─────────────────────────────────────────────────────────────
def link_do_blog(com_posts):
    for l in IDIOMAS:
        for pagina in ('index.html', 'teams.html'):
            arq = idiomas.arquivo(RAIZ, pagina if l == 'pt' else f'{l}/{pagina}')
            s = idiomas.ler_texto(arq)
            s = re.sub(r'<!-- blog:link -->[\s\S]*?<!-- /blog:link -->', '', s)
            if com_posts:
                lk = f'<!-- blog:link --><a class="lnk" href="{url_blog(l)}">{E(TEXTOS[l]["menu_blog"])}</a><!-- /blog:link -->'
                # no rodapé: a coluna Loot Player, depois do último link dela
                s = re.sub(r'(<div><strong>Loot Player</strong>[\s\S]*?)(</div>)', lambda m: m.group(1) + lk + m.group(2), s, count=1)
                # no menu: o último item dos links do menu (no celular o menu de links some, como os outros)
                s = re.sub(r'(<div class="nav-links">[\s\S]*?)(</div>)', lambda m: m.group(1) + lk + m.group(2), s, count=1)
            por(arq, s)


def main(argv):
    global FONTE
    if '--app' in argv:
        FONTE = argv[argv.index('--app') + 1].rstrip('/')
    for l in IDIOMAS:
        pecas(l)   # as travas das peças (o rodapé com o Instagram e o Discord) antes de qualquer arquivo mudar
    posts = ler_posts(argv)
    # a imagem de cada idioma (a do PT serve a quem não tem a própria: o mesmo arquivo); None = só texto
    imgs = {p['slug']: {l: baixar_imagem(p['slug'], p['imagens'][l]) if p['imagens'][l] else None for l in IDIOMAS} for p in posts}
    gerados = [p['slug'] for p in posts]
    sair = []
    for l in IDIOMAS:
        pasta = os.path.join(RAIZ, 'blog') if l == 'pt' else os.path.join(RAIZ, l, 'blog')
        os.makedirs(pasta, exist_ok=True)
        # o post que saiu da rota sai daqui (só as páginas de post desta geração ficam); a remoção é DEPOIS do descarregar (fim do main):
        # se algo parar antes, nada some
        for nome in os.listdir(pasta):
            if nome.endswith('.html') and nome not in ('index.html', 'ler.html') and nome[:-5] not in gerados:
                sair.append((os.path.join(pasta, nome), f'/{"" if l == "pt" else l + "/"}blog/{nome}'))
        por(os.path.join(pasta, 'index.html'), pagina_da_lista(l, posts, imgs, gerados))
        por(os.path.join(pasta, 'ler.html'), pagina_ler(l, gerados))
        for p in posts:
            por(os.path.join(pasta, f"{p['slug']}.html"), pagina_do_post(l, p, imgs[p['slug']][l], gerados))
    # a imagem que nenhum post usa mais sai
    pasta_img = os.path.join(RAIZ, 'blog', 'img')
    if os.path.isdir(pasta_img):
        usadas = {n for pi in imgs.values() for n in pi.values() if n}
        sair += [(os.path.join(pasta_img, nome), None) for nome in os.listdir(pasta_img) if nome not in usadas]
    # o retrato desta geração (a reserva da página quando a rota não responde; e a lista do sitemap)
    # (sem a hora da geração: rodar de novo sem mudança na rota não muda nenhum arquivo)
    retrato = {'posts': [{'slug': p['slug'], 'tipo': p['tipo'], 'sai_em': p['sai_em'],
                          'imagens': {l: ({'url': f"/blog/img/{imgs[p['slug']][l]}", 'largura': p['imagens'][l].get('largura'), 'altura': p['imagens'][l].get('altura')}
                                          if imgs[p['slug']][l] else None) for l in IDIOMAS},
                          'textos': p['textos']} for p in posts]}
    por(idiomas.arquivo(RAIZ, 'blog', 'posts.json'), json.dumps(retrato, ensure_ascii=False, indent=1) + '\n')
    link_do_blog(bool(posts))
    idiomas.rodar()   # o descarregar: tudo o que mudou vai ao disco
    for arq, rotulo in sair:
        os.remove(arq)
        if rotulo:
            print(f'  saiu: {rotulo}')
    print(f'blog: {len(posts)} post(s) · {", ".join(gerados) or "nenhum"}')


if __name__ == '__main__':
    # sem o app (fora do ar, sem internet, erro 5xx): uma frase, sem traceback (revisão de 28/12: o founder roda isto no PowerShell)
    try:
        main(sys.argv[1:])
    except (urllib.error.URLError, OSError, json.JSONDecodeError, UnicodeDecodeError) as e:
        raise SystemExit(f'não deu para falar com o app ({str(getattr(e, "reason", e))[:120]}): nenhuma página mudou. Rode de novo daqui a pouco.')
