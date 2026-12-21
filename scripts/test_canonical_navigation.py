"""Ensure internal page links agree with the canonical URLs in the sitemap."""
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree as ET
import unittest

from seo_predeploy_validator import NS, ORIGIN, Page, target


def canonical_aliases(root):
    """Report links that resolve to a sitemap file via a noncanonical path.

    Preserve intentional query parameters and fragments; this check concerns
    the underlying URL. Other missing resources are covered by preflight.
    """
    root = Path(root).resolve()
    urls = [node.text.strip() for node in
            ET.parse(root / "sitemap.xml").findall("s:url/s:loc", NS)]
    by_file = {target(root, url): url for url in urls}
    aliases = []
    for url in urls:
        page = Page()
        page.feed(target(root, url).read_text(encoding="utf-8"))
        page.close()
        base = urljoin(url, page.base_href or "")
        for href in page.links:
            resolved = urlsplit(urljoin(base, href.strip()))
            if (resolved.scheme not in ("http", "https")
                    or resolved.netloc != urlsplit(ORIGIN).netloc):
                continue
            destination = by_file.get(target(root, resolved.geturl()))
            without_query_fragment = resolved._replace(query="", fragment="").geturl()
            if destination and without_query_fragment != destination:
                aliases.append((url, href, destination))
    return aliases


class QuoteLinks(Page):
    """Collect explicit anchors labelled 'Cotizar proyecto'."""
    def __init__(self):
        super().__init__()
        self.current = None
        self.quotes = []

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        if tag == "a":
            self.current = (dict(attrs).get("href"), [])

    def handle_data(self, data):
        super().handle_data(data)
        if self.current is not None:
            self.current[1].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.current is not None:
            href, parts = self.current
            if " ".join("".join(parts).split()).casefold() == "cotizar proyecto":
                self.quotes.append(href)
            self.current = None
        super().handle_endtag(tag)


class CanonicalNavigationTests(unittest.TestCase):
    def test_fixture_detects_aliases_but_allows_query_and_fragment(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "category").mkdir()
            (root / "index.html").write_text(
                '<a href="/index.html#about">Home alias</a>'
                '<a href="/category/">Directory alias</a>'
                '<a href="/category/index.html?ref=menu#gallery">Canonical</a>'
                '<a href="https://example.org/category/">External</a>',
                encoding="utf-8")
            (root / "category/index.html").write_text(
                '<head><base href="/"></head><a href="/">Home</a>',
                encoding="utf-8")
            (root / "sitemap.xml").write_text(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                f'<url><loc>{ORIGIN}/</loc></url>'
                f'<url><loc>{ORIGIN}/category/index.html</loc></url>'
                '</urlset>', encoding="utf-8")
            self.assertEqual(canonical_aliases(root), [
                (ORIGIN + "/", "/index.html#about", ORIGIN + "/"),
                (ORIGIN + "/", "/category/", ORIGIN + "/category/index.html"),
            ])

    def test_real_site_no_internal_aliases(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(canonical_aliases(root), [],
                         "Link directly to the sitemap canonical, retaining valid fragments")

    def test_project_quote_buttons_reach_existing_quote_page(self):
        root = Path(__file__).resolve().parent.parent
        projects = (
            "cocinas/proyecto-edificio-puerto-montt.html",
            "cocinas/proyecto-las-quemas.html",
            "banos/proyecto-valle-volcanes.html",
        )
        for path in projects:
            with self.subTest(project=path):
                page = QuoteLinks()
                page.feed((root / path).read_text(encoding="utf-8"))
                page.close()
                base = urljoin(ORIGIN + "/" + path, page.base_href or "")
                self.assertEqual([urljoin(base, x or "") for x in page.quotes],
                                 [ORIGIN + "/cotizacion.html"])


if __name__ == "__main__":
    unittest.main()
