"""Regression fixtures for reprocessing previously optimized homepage markup."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "optimize_homepage", ROOT / ".github/scripts/optimize_homepage.py")
optimizer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(optimizer)


def variants(suffix=""):
    replacements, manifest = {}, {}
    for source, slug, widths, sizes, quality in optimizer.SPECS:
        paths = [{"path": f"img/optimizadas/{slug}{suffix}-{width}.webp", "width": width}
                 for width in widths]
        replacements[source] = {
            "src": paths[-1]["path"],
            "srcset": ", ".join(f'{v["path"]} {v["width"]}w' for v in paths),
            "sizes": sizes, "width": 1200, "height": 1000,
        }
        manifest[source] = {"variants": paths}
    return replacements, manifest


class HomepageOptimizerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.index = Path(self.tmp.name) / "index.html"
        self.index_patch = patch.object(optimizer, "INDEX", self.index)
        self.index_patch.start()
        self.addCleanup(self.index_patch.stop)
        sources = [spec[0] for spec in optimizer.SPECS]
        sources += sources[:2]  # reproduce the optimizer's existing 16-image contract
        tags = [f'<img src="{source}" alt="Fixture" loading="lazy">' for source in sources]
        self.original = ('<html><head><link rel="preload" as="image" href="old.webp"></head>'
                         '<body><h1>Fixture</h1><div id="reviews"></div>'
                         '<a href="https://wa.me/56967797864">CTA</a>' +
                         "".join(tags) + '<img id="lightbox" src="" alt=""></body></html>')
        self.index.write_text(self.original, encoding="utf-8")

    def test_initial_and_repeat_updates_are_idempotent(self):
        replacements, manifest = variants()
        self.assertEqual(optimizer.update_home(replacements), 16)
        first = self.index.read_text(encoding="utf-8")
        self.assertEqual(optimizer.update_home(replacements, manifest), 16)
        self.assertEqual(self.index.read_text(encoding="utf-8"), first)
        self.assertEqual(first.count('alt="Fixture" loading="lazy"'), 16)
        self.assertIn('<img id="lightbox" src="" alt="">', first)

    def test_previous_manifest_allows_regenerating_variant_paths(self):
        replacements, manifest = variants()
        optimizer.update_home(replacements)
        new, new_manifest = variants("-new")
        self.assertEqual(optimizer.update_home(new, manifest), 16)
        result = self.index.read_text(encoding="utf-8")
        for original in replacements:
            self.assertNotIn(replacements[original]["src"], result)
            self.assertIn(new[original]["src"], result)
        optimizer.update_home(new, new_manifest)
        self.assertEqual(self.index.read_text(encoding="utf-8"), result)

    def test_unexpected_responsive_source_fails_without_changing_html(self):
        original = self.original.replace('alt="Fixture"', 'srcset="unknown.webp 1x" alt="Fixture"', 1)
        self.index.write_text(original, encoding="utf-8")
        replacements, _ = variants()
        with self.assertRaisesRegex(RuntimeError, "Unexpected existing srcset"):
            optimizer.update_home(replacements)
        self.assertEqual(self.index.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
