"""Offline regression checks for E3. Run: python -m unittest discover -s scripts -p 'test_e3_resources.py'."""
import unittest
import json
import hashlib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://burdeorenovaciones.cl'
NS = {'s': 'http://www.sitemaps.org/schemas/sitemap/0.9'}

class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.base = None
        self.images, self.models, self.scripts = [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'base' and self.base is None and 'href' in a:
            self.base = a['href']
        if tag == 'img':
            self.images.append(a)
        if tag == 'model-viewer':
            self.models.append(a)
        if tag == 'script' and a.get('src'):
            self.scripts.append(a['src'])

def path_for(url):
    p = ROOT / unquote(urlsplit(url).path).lstrip('/')
    return p / 'index.html' if p.is_dir() or urlsplit(url).path.endswith('/') else p

class E3Tests(unittest.TestCase):
    def pages(self):
        for loc in ET.parse(ROOT / 'sitemap.xml').findall('s:url/s:loc', NS):
            url = loc.text.strip()
            page = Resources()
            page.feed(path_for(url).read_text(encoding='utf-8'))
            yield url, page, urljoin(url, page.base or '')

    def test_optimized_logo_and_preserved_original(self):
        orig = ROOT / 'img/LOGO BURDEO.png'
        optimized = ROOT / 'img/optimizadas/logo-burdeo-512.webp'
        self.assertTrue(orig.is_file() and optimized.is_file())
        self.assertLess(optimized.stat().st_size, orig.stat().st_size)
        for url, page, base in self.pages():
            for a in page.images:
                with self.subTest(url=url, src=a.get('src')):
                    self.assertNotEqual(path_for(urljoin(base, a.get('src') or '')), orig)

    def test_optimized_assets_referenced_exist(self):
        for url, page, base in self.pages():
            for a in page.images:
                src = a.get('src') or ''
                if 'img/optimizadas/' in src:
                    with self.subTest(url=url, src=src):
                        self.assertTrue(path_for(urljoin(base, src)).is_file())

    def test_model_sources_and_no_unused_viewer_library(self):
        for url, page, base in self.pages():
            for model in page.models:
                with self.subTest(url=url, model=model):
                    src = (model.get('src') or '').strip()
                    self.assertTrue(src)
                    resolved = urljoin(base, src)
                    self.assertEqual(urlsplit(resolved).netloc, urlsplit(ORIGIN).netloc)
                    self.assertTrue(path_for(resolved).is_file())
                    self.assertEqual(model.get('loading'), 'lazy')
                    if model.get('poster'):
                        self.assertTrue(path_for(urljoin(base, model['poster'])).is_file())
            if any('model-viewer.min.js' in s for s in page.scripts):
                self.assertTrue(page.models, url)

    def test_all_sitemap_images_have_alt_attribute(self):
        for url, page, _ in self.pages():
            for a in page.images:
                with self.subTest(url=url, src=a.get("src")):
                    self.assertIn("alt", a)

    def test_katya_gallery_variants_match_manifest_and_originals(self):
        manifest = json.loads((ROOT / "img/optimizadas/galerias/katya/manifest.json").read_text(encoding="utf-8"))
        page = Resources()
        url = ORIGIN + "/cocinas/proyecto-katya.html"
        page.feed(path_for(url).read_text(encoding="utf-8"))
        for entry in manifest["entries"]:
            with self.subTest(original=entry["source"]):
                original = ROOT / entry["source"]
                data = original.read_bytes()
                header = f"blob {len(data)}".encode() + bytes([0])
                # Git hashes a NUL-terminated blob header followed by exact original bytes.
                self.assertEqual(hashlib.sha1(header + data).hexdigest(), entry["source_git_blob"])
                matches = [img for img in page.images if urljoin(url, img.get("data-full-src", "")) == ORIGIN + "/" + entry["source"]]
                self.assertEqual(len(matches), 1)
                image = matches[0]
                self.assertTrue(image.get("alt"))
                self.assertEqual(image.get("loading"), "lazy")
                variants = entry["variants"]
                self.assertEqual(urljoin(url, image["src"]), ORIGIN + "/" + variants[-1]["path"])
                expected = ", ".join("../" + v["path"] + f' {v["width"]}w' for v in variants)
                self.assertEqual(image["srcset"], expected)
                self.assertEqual(int(image["width"]), variants[-1]["width"])
                self.assertEqual(int(image["height"]), variants[-1]["height"])
                for variant in variants:
                    content = (ROOT / variant["path"]).read_bytes()
                    self.assertEqual(hashlib.sha256(content).hexdigest(), variant["sha"])
                    self.assertEqual(len(content), variant["bytes"])
                    self.assertLess(len(content), 450 * 1024)
                    self.assertLess(len(content), len(data))

if __name__ == '__main__':
    unittest.main()
