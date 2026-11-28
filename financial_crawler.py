from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import scrapy
from parsel import Selector

ZONE = ZoneInfo("America/Sao_Paulo")


class NewsSitemapCrawler(scrapy.Spider):
    """Collect the title and text of the news published on a given day from any sitemap.

    Usage:
        scrapy runspider financial_crawler.py -a sitemap_url=https://www.infomoney.com.br/news-sitemap.xml
        scrapy runspider financial_crawler.py -a sitemap_url=... -a date=2026-11-26 -a output_dir=output
        scrapy runspider financial_crawler.py -a sitemap_url=... -a utc_mislabeled=true   # e.g. Suno
    """

    name = "news_sitemap_crawler"
    custom_settings = {
        "USER_AGENT": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
        ),
        "ROBOTSTXT_OBEY": True,
        # One request per article now, so be polite.
        "DOWNLOAD_DELAY": 0.5,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 4,
        "FEED_EXPORT_ENCODING": "utf-8",
        "FEEDS": {
            "%(output_dir)s/%(site)s-%(date)s.json": {"format": "json", "indent": 2, "overwrite": True},
        },
    }

    def __init__(self, sitemap_url=None, date=None, output_dir=None, utc_mislabeled="false", *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not sitemap_url:
            raise ValueError("Pass the sitemap with -a sitemap_url=<url>")
        self.start_urls = [sitemap_url]
        self.site = urlparse(sitemap_url).netloc.removeprefix("www.")
        self.target_date = (
            datetime.strptime(date, "%Y-%m-%d").date() if date else datetime.now(ZONE).date()
        )
        self.date = self.target_date.isoformat()
        self.output_dir = Path(output_dir or ".").expanduser().resolve().as_posix()
        self.utc_mislabeled = utc_mislabeled.lower() in ("1", "true", "yes")

    def parse(self, response):
        response.selector.remove_namespaces()

        # Sitemap index: follow the child sitemaps whose lastmod is on/after the target day.
        for sitemap in response.xpath("/sitemapindex/sitemap"):
            lastmod = self.parse_datetime(sitemap.xpath("lastmod/text()").get())
            if lastmod is None or lastmod.date() >= self.target_date:
                yield response.follow(sitemap.xpath("loc/text()").get().strip(), callback=self.parse)

        for url in response.xpath("/urlset/url"):
            loc = url.xpath("loc/text()").get("").strip()
            title = url.xpath("news/title/text()").get("").strip()
            published = self.parse_datetime(url.xpath("news/publication_date/text()").get())

            if published is not None:
                # News sitemap: title and date are already here; open the page only for the text.
                if published.date() == self.target_date:
                    yield response.follow(
                        loc,
                        callback=self.parse_article,
                        cb_kwargs={"title": title, "published": published},
                    )
                continue

            # Regular sitemap: lastmod is the *modification* date, so it is only a
            # first filter; the article page tells the real publication date.
            lastmod = self.parse_datetime(url.xpath("lastmod/text()").get())
            if lastmod is None or lastmod.date() >= self.target_date:
                yield response.follow(loc, callback=self.parse_article)

    def parse_article(self, response, title=None, published=None):
        if published is None:
            # Came from a regular sitemap: confirm the publication date on the page.
            published = self.parse_datetime(
                response.css('meta[property="article:published_time"]::attr(content)').get(),
                from_sitemap=False,
            )
            if published is None or published.date() != self.target_date:
                return
        if not title:
            title = (
                response.css('meta[property="og:title"]::attr(content)').get()
                or response.css("h1 ::text").get()
                or response.css("title::text").get("")
            )
        yield {
            "title": title.strip(),
            "url": response.url,
            "published_at": published.isoformat(),
            "text": self.extract_text(response),
        }

    @staticmethod
    def extract_text(response):
        """Find the element holding most of the paragraph text and return its paragraphs.

        Each <p> scores its length for its parent, half for its grandparent and a
        third for its great-grandparent, so the article body wins even when every
        paragraph is wrapped in its own <div> (Valor, Brazil Journal).
        """
        skip = "not(ancestor::footer or ancestor::nav or ancestor::aside or ancestor::header)"
        min_length = 25  # drops noise such as "Publicidade" or empty captions

        def clean(paragraph):
            texts = paragraph.xpath(".//text()[not(ancestor::script or ancestor::style)]").getall()
            return " ".join(" ".join(texts).split())

        scores = defaultdict(float)
        for paragraph in response.xpath(f"//p[{skip}]"):
            length = len(clean(paragraph))
            if length < min_length:
                continue
            node = paragraph.root
            for weight in (1, 1 / 2, 1 / 3):
                node = node.getparent()
                if node is None:
                    break
                scores[node] += length * weight
        if not scores:
            return ""

        body = Selector(root=max(scores, key=scores.get))
        paragraphs = (clean(p) for p in body.xpath(f".//p[{skip}]"))
        return "\n\n".join(p for p in paragraphs if len(p) >= min_length)

    def parse_datetime(self, value, from_sitemap=True):
        """Parse an ISO date and convert it to São Paulo time."""
        if not value:
            return None
        try:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=ZONE)
        elif from_sitemap and self.utc_mislabeled:
            # Some sites (Suno) print UTC time but label it with -03:00.
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(ZONE)
