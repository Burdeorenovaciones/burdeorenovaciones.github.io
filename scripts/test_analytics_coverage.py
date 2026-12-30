"""Every public HTML page uses only the shared, opt-in Analytics integration."""
import re
import unittest
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class AnalyticsCoverage(unittest.TestCase):
    def test_every_public_page_uses_shared_consent(self):
        pages = sorted(p for p in ROOT.rglob('*.html') if 'prototype' not in p.parts and '.git' not in p.parts)
        self.assertGreaterEqual(len(pages), 27)
        for page in pages:
            with self.subTest(page=page.relative_to(ROOT)):
                html = page.read_text(encoding='utf-8')
                self.assertEqual(html.count('src="/analytics-consent.js"'), 1)
                self.assertEqual(html.count('href="/css/analytics-consent.css"'), 1)
                self.assertRegex(html,r'<script src="/analytics-consent\.js" defer></script>')
                self.assertNotRegex(html,r'googletagmanager\.com|google-analytics\.com|G-9KVSLHEYNJ')
                self.assertTrue((ROOT/'analytics-consent.js').is_file())
        for loc in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc'):
            local = urlsplit(loc.text).path.lstrip('/')
            if not local or local.endswith('/'):
                local += 'index.html'
            self.assertIn(ROOT/local,pages)
