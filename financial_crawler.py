from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import scrapy

ZONE = ZoneInfo("America/Sao_Paulo")


class NewsSitemapCrawler(scrapy.Spider):
    """Collect the titles of the news published on a given day from any sitemap.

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
                # News sitemap: everything we need is already here.
                if published.date() == self.target_date:
                    yield {"title": title, "url": loc, "published_at": published.isoformat()}
                continue

            # Regular sitemap: lastmod is the *modification* date, so it is only a
            # first filter; the article page tells the real publication date.
            lastmod = self.parse_datetime(url.xpath("lastmod/text()").get())
            if lastmod is None or lastmod.date() >= self.target_date:
                yield response.follow(loc, callback=self.parse_article)

    def parse_article(self, response):
        published = self.parse_datetime(
            response.css('meta[property="article:published_time"]::attr(content)').get(),
            from_sitemap=False,
        )
        if published is None or published.date() != self.target_date:
            return
        title = (
            response.css('meta[property="og:title"]::attr(content)').get()
            or response.css("h1 ::text").get()
            or response.css("title::text").get("")
        )
        yield {"title": title.strip(), "url": response.url, "published_at": published.isoformat()}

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
