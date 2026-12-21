"""Burdeo's static canonical-link discovery contract (not a Google crawl test).

Runs in the existing Python unittest CI, without network requests or new deps.
"""
from collections import deque
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urldefrag, urljoin
from xml.etree import ElementTree as ET

from seo_predeploy_validator import NS, ORIGIN, Page, target


class CrawlablePage(Page):
    """Count explicit, followable HTML anchors; ignore links inside templates."""

    def __init__(self):
        super().__init__()
        self.inert_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("template", "noscript"):
            self.inert_depth += 1
        if self.inert_depth:
            return
        if tag == "a":
            a = dict(attrs)
            if not (a.get("href") or "").strip():
                return
            if "nofollow" in (a.get("rel") or "").lower().split():
                return
        super().handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.inert_depth:
            if tag in ("template", "noscript"):
                self.inert_depth -= 1
            return
        super().handle_endtag(tag)


def discovery(root):
    """Return sitemap URLs and shortest paths from the canonical home.

    Matches exact canonical URLs, stripping fragments only. Directory aliases,
    query variants, external URLs and JS-only links don't count as direct
    canonical links. The existing preflight checks canonical tags and files.
    """
    root = Path(root).resolve()
    urls = {
        item.text.strip()
        for item in ET.parse(root / "sitemap.xml").findall("s:url/s:loc", NS)
        if item.text and item.text.strip()
    }
    home = ORIGIN + "/"
    if home not in urls:
        raise ValueError("Canonical home must be included in sitemap")
    graph = {}
    for url in urls:
        page = CrawlablePage()
        page.feed(target(root, url).read_text(encoding="utf-8"))
        page.close()
        directives = {token.strip().lower()
                      for value in page.robots for token in value.split(",")}
        if directives.intersection(("nofollow", "none")):
            graph[url] = set()
            continue
        base = urljoin(url, page.base_href or "")
        destinations = {urldefrag(urljoin(base, href.strip())).url
                        for href in page.links}
        graph[url] = destinations & urls
    distance = {home: 0}
    queue = deque([home])
    while queue:
        url = queue.popleft()
        for destination in graph[url]:
            if destination not in distance:
                distance[destination] = distance[url] + 1
                queue.append(destination)
    return urls, distance


class GoogleDiscoveryTests(unittest.TestCase):
    def test_real_site_reachable_by_canonical_anchors(self):
        root = Path(__file__).resolve().parent.parent
        urls, distance = discovery(root)
        self.assertEqual(set(distance), urls,
                         "No static path from home to: " + ", ".join(sorted(urls - set(distance))))

    def _fixture(self, home, category):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "category").mkdir()
            (root / "index.html").write_text(home, encoding="utf-8")
            (root / "category/index.html").write_text(category, encoding="utf-8")
            (root / "project.html").write_text("<h1>Project</h1>", encoding="utf-8")
            paths = ("/", "/category/index.html", "/project.html")
            (root / "sitemap.xml").write_text(
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                + "".join(f"<url><loc>{ORIGIN}{p}</loc></url>" for p in paths)
                + "</urlset>", encoding="utf-8")
            return discovery(root)

    def test_relative_links_and_first_base_href(self):
        urls, distance = self._fixture(
            '<a href="/category/index.html#gallery">Category</a>',
            '<head><base href="/"><base href="/ignored/"></head>'
            '<a href="project.html">Project</a>')
        self.assertEqual(set(distance), urls)
        self.assertEqual(distance[ORIGIN + "/project.html"], 2)

    def test_orphan_is_not_hidden_by_sitemap_or_noncanonical_links(self):
        for markup in (
            '<a href="/category/">Directory alias</a>',
            '<a href="/category/index.html?ref=social">Query variant</a>',
            '<a href="https://example.org/category/index.html">External</a>',
            '<a onclick="location.href=\'/category/index.html\'">JS-only</a>',
            '<a href="/category/index.html" rel="nofollow">Nofollow</a>',
            '<template><a href="/category/index.html">Inert</a></template>',
            '<noscript><a href="/category/index.html">Fallback only</a></noscript>',
        ):
            with self.subTest(markup=markup):
                urls, distance = self._fixture(markup, '<a href="/project.html">Project</a>')
                self.assertEqual(set(distance), {ORIGIN + "/"})
                self.assertEqual(len(urls - set(distance)), 2)

    def test_meta_nofollow_page_not_used_as_bridge(self):
        _, distance = self._fixture(
            '<a href="/category/index.html">Category</a>',
            '<head><meta name="googlebot" content="index, nofollow"></head>'
            '<a href="/project.html">Project</a>')
        self.assertNotIn(ORIGIN + "/project.html", distance)


if __name__ == "__main__":
    unittest.main()
