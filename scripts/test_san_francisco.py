"""Portfolio and editorial regression: actual image resources, crawlability, privacy."""
import re
import unittest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://burdeorenovaciones.cl"
PROJECT = "/remodelaciones/proyecto-san-francisco-puerto-varas.html"
ARTICLE = "/blog/remodelacion-san-francisco-puerto-varas.html"
PREFIX = "/img/optimizadas/galerias/san-francisco/"
SLUGS = set("""fachada acceso estancia escalera habitacion bano ducha fachada-diagonal acceso-lateral
acceso-inicial estancia-obra bano-inicial bano-panel escalera-obra fachada-pilar bano-obra estancia-avance
fachada-inicial frente-obra revestimiento-obra ventanas-avance estancia-acceso puerta-interior escalera-peldanos escalera-luminaria bano-artefactos""".split())

class Markup(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links, self.images, self.canonicals = [], [], []
        self.feed((ROOT / path.lstrip("/")).read_text())
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a": self.links.append(a.get("href", ""))
        if tag == "img" and a.get("src", "").startswith(PREFIX): self.images.append(a)
        if tag == "link" and a.get("rel") == "canonical": self.canonicals.append(a["href"])

class SanFranciscoTests(unittest.TestCase):
    def test_sitemap_canonical_and_contextual_navigation(self):
        locs = [x.text for x in ET.parse(ROOT / "sitemap.xml").findall(".//{*}loc")]
        for path in (PROJECT, ARTICLE):
            self.assertEqual(locs.count(ORIGIN + path), 1)
            self.assertEqual(Markup(path).canonicals, [ORIGIN + path])
            self.assertIn("/cotizacion.html", Markup(path).links)
        self.assertIn(ARTICLE, Markup(PROJECT).links)
        self.assertIn(PROJECT, Markup(ARTICLE).links)
        self.assertIn(PROJECT, Markup("/proyectos.html").links)
        self.assertIn(ARTICLE, Markup("/blog/index.html").links)
        self.assertIn(PROJECT, Markup("/remodelaciones-puerto-montt.html").links)

    def test_selection_and_responsive_metadata(self):
        imgs = Markup(PROJECT).images + Markup(ARTICLE).images
        seen, referenced = set(), set()
        self.assertEqual(len(Markup(PROJECT).images), 15) # hero + 14 gallery records
        for a in imgs:
            self.assertTrue(a.get("alt", "").strip())
            self.assertGreater(int(a["width"]), 0)
            self.assertGreater(int(a["height"]), 0)
            self.assertTrue(a["sizes"])
            self.assertTrue(a.get("loading") == "lazy" or a.get("fetchpriority") == "high")
            variants = [part.strip().split() for part in a["srcset"].split(",")]
            self.assertEqual(len(variants), 2)
            self.assertEqual(variants[0][0], a["src"])
            for src, width in variants:
                self.assertTrue(src.startswith(PREFIX))
                match = re.fullmatch(r"(.+)-(\d+)\.webp", Path(src).name)
                self.assertIsNotNone(match)
                self.assertEqual(width, match[2] + "w")
                self.assertTrue((ROOT / src.lstrip("/")).is_file(), src)
                seen.add(match[1])
                referenced.add(src)
        self.assertEqual(seen, SLUGS)
        files = {"/" + str(f.relative_to(ROOT)) for f in (ROOT / PREFIX.lstrip("/")).glob("*")}
        self.assertEqual(files, referenced)
        self.assertEqual(len(files), 52)

    def test_webp_contains_no_exif_xmp_or_icc_chunks(self):
        for f in (ROOT / PREFIX.lstrip("/")).glob("*.webp"):
            with self.subTest(f=f.name):
                b = f.read_bytes()
                self.assertEqual(b[:4], b"RIFF")
                self.assertEqual(b[8:12], b"WEBP")
                self.assertEqual(int.from_bytes(b[4:8],"little") + 8,len(b))
                i=12
                while i < len(b):
                    kind = b[i:i+4]
                    self.assertNotIn(kind,(b"EXIF",b"XMP ",b"ICCP"))
                    n=int.from_bytes(b[i+4:i+8],"little")
                    i+=8+n+(n%2)
                self.assertEqual(i,len(b))
                self.assertLess(len(b), 500000)

    def test_no_private_source_references(self):
        for path in (PROJECT, ARTICLE):
            raw=(ROOT / path.lstrip("/")).read_text()
            self.assertNotRegex(raw, r"(?i)drive\.google\.com|maps\.google|street.view|IMG_5902|IMG_2434|IMG_5897|IMG_0028")
            self.assertNotRegex(raw, r'(?i)"(?:latitude|longitude|streetAddress)"')

if __name__ == "__main__":
    unittest.main()

