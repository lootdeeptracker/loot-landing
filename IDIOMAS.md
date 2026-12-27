# Idiomas do site

Português na raiz. Inglês, russo e espanhol em `/en/`, `/ru/` e `/es/`, com o mesmo nome de arquivo
(`manual-jogador.html` → `en/manual-jogador.html`). O simulador de cada idioma fica em `/<idioma>/sim/` e usa o mesmo
motor (`/sim/dc.js`) e as mesmas imagens (`/sim/img/`).

**Mudou um texto em português?** Mude também as três traduções e rode, na raiz do repositório:

```
python3 tools/idiomas.py
```

O script põe (e atualiza, sem duplicar) em todas as páginas: o seletor PT · EN · RU · ES, canonical e hreflang, a ida
automática ao idioma do navegador na primeira visita (só nas páginas em português; navegador em outro idioma vai para o
inglês; robô de busca nunca é redirecionado), os caminhos de `/assets/`, a fonte Oswald para os títulos em russo e o
`sitemap.xml`.

Página nova: crie as quatro versões e acrescente o nome em `PAGINAS` no `tools/idiomas.py`. Página legal (como
`privacidade.html` e `termos.html`) entra também em `LEGAIS`: vai ao sitemap mensal, com prioridade baixa e a data da
linha "Versão de dd/mm/aaaa" da própria página (sem essa linha o script para e avisa).

**Mudou o menu do app?** O menu e o header das telas do simulador, nos quatro idiomas, saem de
`tools/menu_do_sim.py` (espelho de `lib/services/menuDoLoot.ts` do app). Ajuste as listas lá e rode:

```
python3 tools/menu_do_sim.py
```
Glossário dos termos: `docs/i18n-glossario.md` do repositório do app.

## O blog (3.10.6)

O blog (`/blog/` nos 4 idiomas) é a versão CURTA dos posts do Espaço Mantis que você levou à landing no /admin do Loot
(Comunidade › Espaço Mantis › abrir o post › "Blog da landing · versão curta"). O texto e o gráfico vêm do Loot. Para publicar:

```
python3 tools/blog.py
```

O script lê a rota pública do app (só a versão curta), gera a lista e uma página por post nos 4 idiomas, baixa os gráficos para
`blog/img/`, põe o link "Blog" no menu e no rodapé (só quando há post) e roda o `tools/idiomas.py` (sitemap incluso). Se a rota
não responder, ele para sem mexer em nada. Depois, é o commit e o push de sempre.

Entre uma geração e outra, a página do blog se completa sozinha no navegador (`assets/loot-blog.js`): o post novo aparece na lista
e o que saiu do ar some. Rodar o script de novo deixa o HTML (o que o Google lê) igual. Teste: `python3 tools/teste_blog.py`.
