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


    def test_nested_page_respects_first_base_href(self):
        for base, markup, expected in (
            ('<base href="/">', '<a href="index.html">Home</a><img src="logo.png" alt="Logo">', None),
            ('<base href="/"><base href="/wrong/">', '<a href="index.html">Home</a>', None),
            ('<base href="/">', '<a href="missing.html">Missing</a>', "missing local link"),
            ('<base href="/">', '<img src="missing.png" alt="Missing">', "missing image"),
            ('', '<img src="logo.png" alt="Logo">', "missing image"),
        ):
            with self.subTest(base=base, markup=markup), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "blog").mkdir()
                (root / "robots.txt").write_text(f"Sitemap: {ORIGIN}/sitemap.xml", encoding="utf-8")
                (root / "sitemap.xml").write_text(
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ORIGIN}/blog/</loc></url></urlset>',
                    encoding="utf-8")
                (root / "index.html").write_text('<html><head><meta name="robots" content="noindex"></head><body></body></html>', encoding="utf-8")
                (root / "logo.png").write_bytes(b"image fixture")
                (root / "blog/index.html").write_text(
                    f'<html><head>{base}<title>Blog</title><meta name="description" content="Blog">'
                    f'<link rel="canonical" href="{ORIGIN}/blog/"></head><body><h1>Blog</h1>{markup}</body></html>',
                    encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    result = main(tmp)
                self.assertEqual(result, int(expected is not None))
                if expected:
                    self.assertIn(expected, output.getvalue())

    def test_responsive_image_candidates(self):
        cases = (
            ('<img src="/small.webp" alt="Example" srcset="/small.webp 400w, /missing.webp 800w">', "img[srcset]: /missing.webp"),
            ('<picture><source srcset="/missing.webp 2x"><img src="/small.webp" alt="Example"></picture>', "source[srcset]: /missing.webp"),
            ('<link rel="preload" as="image" imagesrcset="/small.webp 1x, /missing.webp 2x"><img src="/small.webp" alt="Example">', "link[imagesrcset]: /missing.webp"),
            ('<img alt="Example" srcset="small.webp 1x,\n large.webp 2x">', None),
            ('<img alt="Example" srcset="small.webp, large.webp">', None),
            ('<img alt="Example" srcset="data:image/png;base64,AAAA 1x, large.webp 2x">', None),
            ('<img alt="Example" srcset="data:image/png;base64,AAAA 1x, missing.webp 2x">', "img[srcset]: missing.webp"),
            ('<img alt="Example" srcset="small.webp 1x, https://example.org/other.webp 2x">', None),
            ('<img alt="Example" srcset="photo,wide.webp 1x, large.webp?v=2#photo 2x">', None),
            ('<img alt="Example" srcset="photo%20wide.webp 1x, //burdeorenovaciones.cl/large.webp 2x">', None),
            ('<img alt="Example" srcset="https://burdeorenovaciones.cl/missing.webp 2x">', "img[srcset]: https://burdeorenovaciones.cl/missing.webp"),
            ('<img src="small.webp" alt="Example" data-full-src="large.webp">', None),
        )
        for markup, expected in cases:
            with self.subTest(markup=markup), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "blog").mkdir()
                (root / "robots.txt").write_text(f"Sitemap: {ORIGIN}/sitemap.xml", encoding="utf-8")
                (root / "sitemap.xml").write_text(
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ORIGIN}/blog/</loc></url></urlset>',
                    encoding="utf-8")
                for name in ("small.webp", "large.webp", "photo,wide.webp", "photo wide.webp"):
                    (root / name).write_bytes(b"image fixture")
                (root / "blog/index.html").write_text(
                    f'<html><head><base href="/"><title>Blog</title><meta name="description" content="Blog">'
                    f'<link rel="canonical" href="{ORIGIN}/blog/"></head><body><h1>Blog</h1>{markup}</body></html>',
                    encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    result = main(tmp)
                self.assertEqual(result, int(expected is not None))
                if expected:
                    self.assertIn("missing image candidate " + expected, output.getvalue())

    def test_gallery_original_is_valid_local_file(self):
        cases = (("original.jpg", True), ("missing.jpg", False),
                 ("https://example.org/photo.jpg", False), ("", False))
        for original, valid in cases:
            with self.subTest(original=original), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "robots.txt").write_text(f"Sitemap: {ORIGIN}/sitemap.xml", encoding="utf-8")
                (root / "sitemap.xml").write_text(
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ORIGIN}/</loc></url></urlset>',
                    encoding="utf-8")
                # Heavy originals are intentionally allowed because only the modal requests them.
                (root / "original.jpg").write_bytes(b"x" * (451 * 1024))
                (root / "small.webp").write_bytes(b"fixture")
                (root / "index.html").write_text(
                    f'<html><head><title>Example</title><meta name="description" content="Example">'
                    f'<link rel="canonical" href="{ORIGIN}/"></head><body><h1>Example</h1>'
                    f'<img src="small.webp" alt="Example" data-full-src="{original}"></body></html>',
                    encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    result = main(tmp)
                self.assertEqual(result, int(not valid))
                if valid:
                    self.assertIn("warnings: 0", output.getvalue())
                else:
                    self.assertIn("invalid gallery original", output.getvalue())

    def test_local_fragments_and_nested_navigation(self):
        cases = (
            ('<a href="../#about">About</a>', None),
            ('<a href="/#legacy">Legacy</a>', None),
            ('<a href="/#caf%C3%A9">Encoded</a>', None),
            ('<a href="/#top">Top</a><a href="#">Same page</a>', None),
            ('<a href="/#:~:text=Example">Text directive</a>', None),
            ('<a href="/#about:~:text=Example">Combined</a>', None),
            ('<a href="/#missing">Missing anchor</a>', "missing local fragment"),
            ('<a href="index.html#missing">Missing local anchor</a>', "missing local fragment"),
            ('<a href="missing.html">Relative missing page</a>', "missing local link"),
            ('<a href="https://example.org/#absent">External</a>', None),
        )
        for markup, expected in cases:
            with self.subTest(markup=markup), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "blog").mkdir()
                (root / "robots.txt").write_text(f"Sitemap: {ORIGIN}/sitemap.xml", encoding="utf-8")
                (root / "sitemap.xml").write_text(
                    f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{ORIGIN}/blog/</loc></url></urlset>',
                    encoding="utf-8")
                (root / "index.html").write_text(
                    '<html><head><meta name="robots" content="noindex"></head>'
                    '<body><section id="about"></section><a name="legacy"></a><p id="café">Example</p></body></html>',
                    encoding="utf-8")
                (root / "blog/index.html").write_text(
                    f'<html><head><title>Blog</title><meta name="description" content="Blog">'
                    f'<link rel="canonical" href="{ORIGIN}/blog/"></head><body><h1>Blog</h1>{markup}</body></html>',
                    encoding="utf-8")
                output = StringIO()
                with redirect_stdout(output):
                    result = main(tmp)
                self.assertEqual(result, int(expected is not None))
                if expected:
                    self.assertIn(expected, output.getvalue())


if __name__ == "__main__":
    unittest.main()
