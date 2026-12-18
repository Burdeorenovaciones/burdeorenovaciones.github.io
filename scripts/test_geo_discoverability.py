"""Static regression checks for search discoverability and shared business identity.
No network requests; not evidence of indexing, crawler visits, or ranking.
"""
import json
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.robotparser import RobotFileParser

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://burdeorenovaciones.cl/"
BUSINESS = ORIGIN + "#business"
BOTS = ("OAI-SearchBot", "PerplexityBot", "Googlebot", "Bingbot")
SERVICES = ("remodelaciones-puerto-montt.html", "muebles-a-medida-puerto-montt.html",
            "cocinas/index.html", "banos/index.html", "quinchos/index.html")


class Page(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=False)
        self.meta = []
        self.canonical = []
        self.nodes = []
        self.script = None
        self.feed(raw)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            self.meta.append(a)
        if tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href"))
        if tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self.script = []

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            doc = json.loads("".join(self.script))
            self.nodes.extend(doc.get("@graph", [doc]) if isinstance(doc, dict) else doc)
            self.script = None


def sitemap_urls():
    return [e.text for e in ET.parse(ROOT / "sitemap.xml").findall(".//{*}loc")]


def read_page(url):
    path = unquote(urlsplit(url).path).lstrip("/")
    if not path or path.endswith("/"):
        path += "index.html"
    return Page((ROOT / path).read_text(encoding="utf-8"))


def restrictive_directives(page):
    relevant = {"robots", *(bot.lower() for bot in BOTS)}
    for meta in page.meta:
        if (meta.get("name") or "").lower() not in relevant:
            continue
        content = (meta.get("content") or "").lower()
        if re.search(r"\b(?:noindex|none|nosnippet)\b|\bmax-snippet\s*:\s*0\b", content):
            yield content


class GeoDiscoverability(unittest.TestCase):
    def test_search_crawlers_allowed_on_public_sitemap(self):
        raw = (ROOT / "robots.txt").read_text(encoding="utf-8")
        # robotparser covers current simple prefix policy; intentionally require
        # human review if future patterns need full REP matching semantics.
        for line in raw.splitlines():
            rule = line.split("#", 1)[0].strip()
            if re.match(r"(?i)^(allow|disallow)\s*:", rule):
                self.assertNotRegex(rule.split(":", 1)[1], r"[\x2a\x24]")
        robots = RobotFileParser()
        robots.parse(raw.splitlines())
        urls = sitemap_urls()
        self.assertTrue(urls)
        self.assertIn(ORIGIN + "sitemap.xml", robots.site_maps() or [])
        for bot in BOTS:
            for url in urls:
                with self.subTest(bot=bot, url=url):
                    self.assertTrue(robots.can_fetch(bot, url))

    def test_sitemap_pages_allow_search_snippets(self):
        for url in sitemap_urls():
            with self.subTest(url=url):
                page = read_page(url)
                self.assertEqual(page.canonical, [url])
                self.assertEqual(list(restrictive_directives(page)), [])

    def test_restrictive_meta_fixtures(self):
        for name in ("robots", *BOTS):
            for value in ("noindex", "none", "nosnippet", "max-snippet:0"):
                with self.subTest(name=name, value=value):
                    self.assertTrue(list(restrictive_directives(Page(f'<meta name="{name}" content="{value}">'))))
        self.assertFalse(list(restrictive_directives(Page('<meta name="robots" content="index,follow,max-image-preview:large">'))))

    def test_catalog_links_to_canonical_service_nodes(self):
        business = next(n for n in read_page(ORIGIN).nodes if n.get("@id") == BUSINESS)
        offers = business["hasOfferCatalog"]["itemListElement"]
        self.assertEqual(len(offers), len(SERVICES))
        for offer in offers:
            item = offer["itemOffered"]
            url = item["url"]
            with self.subTest(url=url):
                service = next(n for n in read_page(url).nodes if n.get("@type") == "Service")
                self.assertEqual(item.get("@id"), service["@id"])
                self.assertEqual(item["name"], service["name"])
                self.assertEqual(item["provider"]["@id"], BUSINESS)

    def test_quote_service_links_to_same_business(self):
        url = ORIGIN + "cotizacion.html"
        services = [n for n in read_page(url).nodes if n.get("@type") == "Service"]
        self.assertEqual(len(services), 1)
        service = services[0]
        self.assertEqual(service.get("@id"), url + "#service")
        self.assertEqual(service["url"], url)
        business = next(n for n in read_page(ORIGIN).nodes if n.get("@id") == BUSINESS)
        self.assertEqual(service["provider"].get("@id"), BUSINESS)
        for key in ("name", "url", "telephone", "email"):
            self.assertEqual(service["provider"][key], business[key])

    def test_services_link_to_same_home_business(self):
        home = read_page(ORIGIN)
        businesses = [n for n in home.nodes if n.get("@id") == BUSINESS]
        self.assertEqual(len(businesses), 1)
        business = businesses[0]
        self.assertEqual(business["name"], "Burdeo Renovaciones")
        self.assertEqual(business["url"], ORIGIN)
        providers = business["hasOfferCatalog"]["itemListElement"]
        self.assertEqual({x["itemOffered"]["url"] for x in providers}, {ORIGIN + p for p in SERVICES})
        for path in SERVICES:
            url = ORIGIN + path
            with self.subTest(url=url):
                service = [n for n in read_page(url).nodes if n.get("@type") == "Service"]
                self.assertEqual(len(service), 1)
                service = service[0]
                self.assertEqual(service["@id"], url + "#service")
                self.assertEqual(service["url"], url)
                provider = service["provider"]
                self.assertEqual(provider["@id"], BUSINESS)
                for k in ("name", "url", "telephone"):
                    self.assertEqual(provider[k], business[k])


if __name__ == "__main__":
    unittest.main()
