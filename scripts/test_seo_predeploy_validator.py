import unittest
import tempfile
from pathlib import Path
from contextlib import redirect_stdout
from io import StringIO
from seo_predeploy_validator import blocks_indexing, main, ORIGIN

class RobotsTests(unittest.TestCase):
    def test_blocking(self):
        for value in ("none", "follow, none", " NOINDEX ", "index, NOINDEX"):
            with self.subTest(value=value):
                self.assertTrue(blocks_indexing([value]))

    def test_nonblocking(self):
        for value in ("index, follow", "nofollow", "max-snippet:0", ""):
            with self.subTest(value=value):
                self.assertFalse(blocks_indexing([value]))

class LocalResourceTests(unittest.TestCase):
    def test_missing_resources_fail(self):
        for markup, expected in (('<img src="/missing.png" alt="Example">', "missing image"),
                                 ('<a href="/missing.html">Example</a>', "missing local link"),
                                 ('<a href="/index.html">Example</a>', None)):
            with self.subTest(markup=markup), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "robots.txt").write_text(f"Sitemap: {ORIGIN}/sitemap.xml", encoding="utf-8")
                (root / "sitemap.xml").write_text(
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ORIGIN}/</loc></url></urlset>',
                    encoding="utf-8")
                (root / "index.html").write_text(
                    f'<html><head><title>Example</title><meta name="description" content="Example">'
                    f'<link rel="canonical" href="{ORIGIN}/"></head><body><h1>Example</h1>{markup}</body></html>',
                    encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    result = main(tmp)
                self.assertEqual(result, int(expected is not None))
                if expected:
                    self.assertIn("FAIL:", output.getvalue())
                    self.assertIn(expected, output.getvalue())


if __name__ == "__main__":
    unittest.main()
