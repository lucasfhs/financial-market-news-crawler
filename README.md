[English](#english) · [Português](#português)

---

## English

A Scrapy spider that collects the **title and text of the news published on a given day** by Brazilian financial news portals. It uses the portal's [news sitemap](https://developers.google.com/search/docs/crawling-indexing/sitemaps/news-sitemap) to find the day's articles, then opens each one to read its text.

### Setup

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Usage

```bash
scrapy runspider financial_crawler.py -a sitemap_url=<sitemap URL> [-a date=YYYY-MM-DD] [-a output_dir=<folder>] [-a utc_mislabeled=true]
```

| Argument | Required | Default | Description |
|---|---|---|---|
| `sitemap_url` | yes | — | The portal's news sitemap (or a sitemap index). |
| `date` | no | today | Day to collect, in `YYYY-MM-DD`, São Paulo time. |
| `output_dir` | no | `.` | Folder for the output file. Created if it doesn't exist. |
| `utc_mislabeled` | no | `false` | Set to `true` for sites whose sitemap prints UTC time but labels it `-03:00` (Suno). |

Example:

```bash
scrapy runspider financial_crawler.py -a sitemap_url=https://www.infomoney.com.br/news-sitemap.xml -a date=2026-11-27 -a output_dir=output
```

The ready-to-run command for each supported portal is in [commands.json](commands.json). To run one by name:

```bash
eval "$(jq -r '.["InfoMoney"]' commands.json)"
```

### Output

`<output_dir>/<site>-<date>.json`, for example `output/infomoney.com.br-2026-11-27.json`:

```json
[
  {
    "title": "Dia de Sorte: confira o resultado do concurso 1358 sorteado nesta sexta-feira (27)",
    "url": "https://www.infomoney.com.br/consumo/dia-de-sorte-confira-o-resultado-do-concurso-1358-sorteado-nesta-sexta-feira-27/",
    "published_at": "2026-11-27T21:31:31-03:00",
    "text": "Paragraph one...\n\nParagraph two..."
  }
]
```

`published_at` is always converted to São Paulo time (`America/Sao_Paulo`).

### Supported portals

| Portal | Sitemap |
|---|---|
| InfoMoney | `https://www.infomoney.com.br/news-sitemap.xml` |
| Valor Econômico | `https://valor.globo.com/sitemap/valor/news.xml` |
| CNN Brasil | `https://admin.cnnbrasil.com.br/sitemap-news.xml` |
| InvestNews | `https://investnews.com.br/sitemap-news.xml` |
| Seu Dinheiro | `https://www.seudinheiro.com/news-sitemap.xml` |
| Bloomberg Línea | `https://www.bloomberglinea.com.br/arc/outboundfeeds/news-sitemap.xml/?outputType=xml` |
| Brazil Journal | `https://braziljournal.com/google-news.xml` |
| Suno | `https://www.suno.com.br/noticias/news-sitemap.xml` (needs `utc_mislabeled=true`) |

### How it works

- **News sitemap:** title and publication date come straight from the sitemap; the article page is opened only for the text.
- **Sitemap index:** child sitemaps are followed only if their `lastmod` is on or after the target day.
- **Regular sitemap** (no title or publication date): `lastmod` is used as a first filter, then each article page is opened to read `article:published_time` and `og:title`. Slower, since many candidates end up on other days.
- **Text:** the spider picks the element holding most of the page's paragraph text and returns its paragraphs, separated by a blank line. Paragraphs under 25 characters (e.g. "Publicidade") are dropped.
- A browser `User-Agent` is sent because some portals (behind Cloudflare) return `403` to Scrapy's default one. `robots.txt` is respected.

### Limitations

- News sitemaps only cover the **last 2–3 days**. Older dates return nothing, and the spider logs a warning.
- CNN Brasil's sitemap covers every section, not only business news.
- Non-news pages that appear in a sitemap (e.g. lottery results on InfoMoney) are not filtered out.
- `.xml.gz` sitemaps are not supported.
- Text extraction is generic: it may include a short author bio at the end, and it gets only the free part of paywalled articles.
- Before adding a new portal, compare the sitemap time with the article's `article:published_time` on 2 or 3 articles to know whether it needs `utc_mislabeled=true`.

---

## Português

Um spider Scrapy que coleta o **título e o texto das notícias publicadas em um dia** por portais brasileiros de finanças. Ele usa o [sitemap de notícias](https://developers.google.com/search/docs/crawling-indexing/sitemaps/news-sitemap) do portal para achar as notícias do dia e depois abre cada uma para ler o texto.

### Instalação

Requer Python 3.11 ou mais recente.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Uso

```bash
scrapy runspider financial_crawler.py -a sitemap_url=<URL do sitemap> [-a date=AAAA-MM-DD] [-a output_dir=<pasta>] [-a utc_mislabeled=true]
```

| Argumento | Obrigatório | Padrão | Descrição |
|---|---|---|---|
| `sitemap_url` | sim | — | Sitemap de notícias do portal (ou um índice de sitemaps). |
| `date` | não | hoje | Dia a coletar, no formato `AAAA-MM-DD`, no horário de São Paulo. |
| `output_dir` | não | `.` | Pasta do arquivo de saída. É criada se não existir. |
| `utc_mislabeled` | não | `false` | Use `true` nos sites cujo sitemap mostra o horário em UTC mas marcado como `-03:00` (Suno). |

Exemplo:

```bash
scrapy runspider financial_crawler.py -a sitemap_url=https://www.infomoney.com.br/news-sitemap.xml -a date=2026-11-27 -a output_dir=output
```

O comando pronto de cada portal está em [commands.json](commands.json). Para rodar um pelo nome:

```bash
eval "$(jq -r '.["InfoMoney"]' commands.json)"
```

### Saída

`<output_dir>/<site>-<data>.json`, por exemplo `output/infomoney.com.br-2026-11-27.json`:

```json
[
  {
    "title": "Dia de Sorte: confira o resultado do concurso 1358 sorteado nesta sexta-feira (27)",
    "url": "https://www.infomoney.com.br/consumo/dia-de-sorte-confira-o-resultado-do-concurso-1358-sorteado-nesta-sexta-feira-27/",
    "published_at": "2026-11-27T21:31:31-03:00",
    "text": "Primeiro parágrafo...\n\nSegundo parágrafo..."
  }
]
```

O `published_at` é sempre convertido para o horário de São Paulo (`America/Sao_Paulo`).

### Portais suportados

| Portal | Sitemap |
|---|---|
| InfoMoney | `https://www.infomoney.com.br/news-sitemap.xml` |
| Valor Econômico | `https://valor.globo.com/sitemap/valor/news.xml` |
| CNN Brasil | `https://admin.cnnbrasil.com.br/sitemap-news.xml` |
| InvestNews | `https://investnews.com.br/sitemap-news.xml` |
| Seu Dinheiro | `https://www.seudinheiro.com/news-sitemap.xml` |
| Bloomberg Línea | `https://www.bloomberglinea.com.br/arc/outboundfeeds/news-sitemap.xml/?outputType=xml` |
| Brazil Journal | `https://braziljournal.com/google-news.xml` |
| Suno | `https://www.suno.com.br/noticias/news-sitemap.xml` (precisa de `utc_mislabeled=true`) |

### Como funciona

- **Sitemap de notícias:** título e data de publicação vêm direto do sitemap; a página da notícia só é aberta para pegar o texto.
- **Índice de sitemaps:** só segue os sub-sitemaps com `lastmod` igual ou depois do dia pedido.
- **Sitemap comum** (sem título nem data de publicação): usa o `lastmod` como primeiro filtro e depois abre cada notícia para ler o `article:published_time` e o `og:title`. É mais lento, porque muitas candidatas acabam sendo de outros dias.
- **Texto:** o spider escolhe o elemento com mais texto em parágrafos na página e devolve esses parágrafos, separados por uma linha em branco. Parágrafos com menos de 25 caracteres (como "Publicidade") são descartados.
- Envia um `User-Agent` de navegador, porque alguns portais (atrás da Cloudflare) devolvem `403` para o padrão do Scrapy. O `robots.txt` é respeitado.

### Limitações

- Os sitemaps de notícias só cobrem os **últimos 2 a 3 dias**. Datas mais antigas não retornam nada, e o spider avisa no log.
- O sitemap da CNN Brasil traz todas as editorias, não só economia.
- Páginas que não são notícia mas aparecem no sitemap (como resultados de loteria no InfoMoney) não são filtradas.
- Sitemaps `.xml.gz` não são suportados.
- A extração do texto é genérica: pode trazer uma bio curta do autor no fim e só pega a parte aberta de notícias com paywall.
- Antes de adicionar um portal novo, compare o horário do sitemap com o `article:published_time` de 2 ou 3 notícias para saber se ele precisa de `utc_mislabeled=true`.
# financial-market-news-crawler
