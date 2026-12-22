"""Contract for the shared navigation across public sitemap pages."""
import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://burdeorenovaciones.cl/"
DESKTOP = {"/", "/#about", "/remodelaciones-puerto-montt.html", "/proyectos.html",
           "/blog/", "/#reviews", "/cotizacion.html"}
MOBILE = DESKTOP | {"/muebles-a-medida-puerto-montt.html", "/cocinas/index.html",
                    "/banos/index.html", "/quinchos/index.html"}
FOOTER = MOBILE

class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)

def internal_links(fragment, page):
    parser = Links()
    parser.feed(fragment)
    links = []
    for href in parser.hrefs:
        url = urlsplit(urljoin(page, href))
        if url.netloc == "burdeorenovaciones.cl":
            links.append(url.path + ("#" + url.fragment if url.fragment else ""))
    return links

def section(html, classes):
    match = re.search(r'<(ul|div)\b[^>]*class="(?:' + classes + r')"[^>]*>(.*?)</\1>', html, re.S)
    if not match:
        raise AssertionError("Navigation section not found: " + classes)
    return match.group(2)

class NavigationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = []
        for loc in ET.parse(ROOT / "sitemap.xml").findall(".//{*}loc"):
            url = loc.text
            path = urlsplit(url).path.lstrip("/")
            if not path or path.endswith("/"):
                path += "index.html"
            cls.pages.append((path, url, (ROOT / path).read_text(encoding="utf-8")))
        if not cls.pages:
            raise AssertionError("Empty sitemap")

    def test_desktop_links(self):
        for path, url, html in self.pages:
            with self.subTest(path=path):
                nav = re.search(r'<nav\b[^>]*>.*?</nav>', html, re.S).group()
                base = ORIGIN if re.search(r'<base\s+href="/"', html) else url
                links = internal_links(section(nav, "nav-links|br-nav-links"), base)
                self.assertCountEqual(links, DESKTOP)

    def test_mobile_links(self):
        for path, url, html in self.pages:
            with self.subTest(path=path):
                nav = re.search(r'<nav\b[^>]*>.*?</nav>', html, re.S).group()
                base = ORIGIN if re.search(r'<base\s+href="/"', html) else url
                links = internal_links(section(nav, "mobile-menu|br-mobile-menu"), base)
                self.assertCountEqual(links, MOBILE)
                self.assertIn('https://wa.me/56967797864', nav)

    def test_mobile_scroll(self):
        for path, _, html in self.pages:
            with self.subTest(path=path):
                style = re.search(r'<style id="burdeo-nav-consistency">(.*?)</style>', html, re.S)
                self.assertIsNotNone(style)
                self.assertIn("overflow-y:auto", style.group(1))
                self.assertIn("100dvh", style.group(1))

    def test_all_footers(self):
        count = 0
        for path, url, html in self.pages:
            footers = re.findall(r'<footer\b[^>]*>.*?</footer>', html, re.S)
            with self.subTest(path=path):
                self.assertEqual(len(footers), 1)
                count += 1
                footer = footers[0]
                base = ORIGIN if re.search(r'<base\s+href="/"', html) else url
                group = re.search(r'<h[24]>Enlaces</h[24]>\s*<ul\b[^>]*>(.*?)</ul>', footer, re.S)
                self.assertIsNotNone(group)
                self.assertCountEqual(internal_links(group.group(1), base), FOOTER)
                self.assertIn('https://www.instagram.com/burdeorenovaciones/', footer)
                self.assertIn('mailto:hola@burdeorenovaciones.cl', footer)
                self.assertIn('https://wa.me/56967797864', footer)
                if 'class="br-common-footer"' in footer:
                    self.assertIn('href="/css/burdeo-common-footer.css"', html)
        self.assertEqual(count, len(self.pages))

    def test_social_icons_are_inline_svg_and_other_icons_keep_fontawesome(self):
        script = (ROOT / "social-nav.js").read_text(encoding="utf-8")
        icons = re.findall(r"icon: '(<svg\b.*?</svg>)'", script, re.S)
        self.assertEqual(len(icons), 4)
        for icon in icons:
            with self.subTest(icon=icon[:80]):
                self.assertEqual(ET.fromstring(icon).tag, "{http://www.w3.org/2000/svg}svg")
        self.assertNotIn("ensureFontAwesome", script)
        self.assertNotIn("font-awesome", script.lower())
        for path, _, html in self.pages:
            if re.search(r'class=["\'][^"\']*\bfa-[\w-]+', html):
                with self.subTest(path=path):
                    self.assertRegex(html, r'<link\b[^>]*href=["\'][^"\']*(?:font-awesome|fontawesome)[^"\']*["\']')
