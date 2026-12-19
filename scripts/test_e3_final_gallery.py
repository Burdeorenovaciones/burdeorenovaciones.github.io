"""Regression gates for the final E3 gallery batch (26 preserved originals)."""
import hashlib
import json
import unittest
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://burdeorenovaciones.cl"
MANIFEST = ROOT / "img/optimizadas/galerias/e3-final/manifest.json"


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))


def absolute(page, value):
    return unquote(urlsplit(urljoin(ORIGIN + "/" + page, value)).path).lstrip("/")


class FinalGalleryTests(unittest.TestCase):
    def test_preserve_originals_and_verify_responsive_variants(self):
        entries = json.loads(MANIFEST.read_text(encoding="utf-8"))["entries"]
        self.assertEqual(len(entries), 26)
        self.assertEqual(len({e["source"] for e in entries}), 26)
        self.assertEqual(Counter(e["page"] for e in entries), {
            "cocinas/proyecto-chacana.html": 2, "cocinas/proyecto-frutillar.html": 2,
            "cocinas/proyecto-ft.html": 8, "cocinas/proyecto-luigi.html": 2,
            "cocinas/proyecto-william.html": 5, "quinchos/ft-alerce.html": 2,
            "quinchos/soldeoriente.html": 4, "cocinas/proyecto-las-quemas.html": 1,
        })
        seen = set()
        for entry in entries:
            with self.subTest(source=entry["source"]):
                original = (ROOT / entry["source"]).read_bytes()
                header = f"blob {len(original)}".encode() + bytes([0])
                self.assertEqual(hashlib.sha1(header + original).hexdigest(), entry["source_git_blob"])
                self.assertEqual(len(original), entry["source_bytes"])
                page = entry["page"]
                parser = Images()
                parser.feed((ROOT / page).read_text(encoding="utf-8"))
                matches = [img for img in parser.images if img.get("data-full-src") and
                           absolute(page, img["data-full-src"]) == entry["source"]]
                self.assertEqual(len(matches), 1)
                image = matches[0]
                self.assertTrue(image.get("alt"))
                self.assertEqual(image.get("loading"), "lazy")
                self.assertEqual(image.get("decoding"), "async")
                self.assertTrue(image.get("sizes"))
                self.assertNotIn(entry["source"], [absolute(page, img.get("src", "")) for img in parser.images])
                variants = entry["variants"]
                self.assertEqual(len(variants), 2)
                self.assertLess(variants[0]["width"], variants[1]["width"])
                largest = variants[-1]
                self.assertEqual(absolute(page, image["src"]), largest["path"])
                self.assertEqual(image["srcset"], ", ".join("../" + v["path"] + f' {v["width"]}w' for v in variants))
                self.assertEqual(int(image["width"]), largest["width"])
                self.assertEqual(int(image["height"]), largest["height"])
                for variant in variants:
                    self.assertNotIn(variant["path"], seen)
                    seen.add(variant["path"])
                    data = (ROOT / variant["path"]).read_bytes()
                    self.assertEqual(data[:4], b"RIFF")
                    self.assertEqual(data[8:12], b"WEBP")
                    self.assertEqual(len(data), variant["bytes"])
                    self.assertEqual(hashlib.sha256(data).hexdigest(), variant["sha"])
                    self.assertLess(len(data), min(len(original), 450 * 1024))
                    self.assertLessEqual(variant["width"], entry["original_width"])
                    self.assertAlmostEqual(variant["height"], entry["original_height"] *
                                           variant["width"] / entry["original_width"], delta=1)
                    self.assertGreaterEqual(variant["psnr"], 33)
                    self.assertGreaterEqual(variant["display_psnr"], 38)
        self.assertEqual(len(seen), 52)


if __name__ == "__main__":
    unittest.main()
