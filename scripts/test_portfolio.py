"""Project catalog contract: every indexed project remains discoverable without JS."""
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
import unittest

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://burdeorenovaciones.cl'

class Catalog(HTMLParser):
    def __init__(self, raw):
        super().__init__()
        self.cards, self.links, self.buttons, self.ids = [], [], [], {}
        self.current = None
        self.feed(raw)
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get('class', '').split()
        if a.get('id'):
            self.ids[a['id']] = a
        if tag == 'article' and 'pf-project' in classes:
            self.current = {'attrs': a, 'links': [], 'images': []}
            self.cards.append(self.current)
        if tag == 'a':
            self.links.append(a.get('href'))
            if self.current is not None and 'pf-project-link' in classes:
                self.current['links'].append(a.get('href'))
        if tag == 'img' and self.current is not None:
            self.current['images'].append(a)
        if tag == 'button' and 'data-filter' in a:
            self.buttons.append(a)
    def handle_endtag(self, tag):
        if tag == 'article':
            self.current = None

class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.raw = (ROOT / 'proyectos.html').read_text()
        self.catalog = Catalog(self.raw)
    def test_all_sitemap_project_pages_have_native_links(self):
        paths = [urlsplit(n.text).path for n in ET.parse(ROOT/'sitemap.xml').findall('.//{*}loc')]
        expected = [p for p in paths if p.startswith(('/cocinas/', '/banos/', '/quinchos/', '/remodelaciones/')) and not p.endswith('/index.html')]
        links = [c['links'][0] for c in self.catalog.cards if len(c['links']) == 1]
        self.assertCountEqual(links, expected)
        self.assertEqual(len(links), len(set(links)))
        self.assertEqual(len(links), 14)
        self.assertTrue(all('hidden' not in c['attrs'] for c in self.catalog.cards))
        self.assertIn('hidden', self.catalog.ids['pf-controls'])
    def test_filters_match_real_cards_and_preserved_context_links(self):
        self.assertEqual(Counter(c['attrs']['data-category'] for c in self.catalog.cards),
                         {'cocinas': 10, 'banos': 1, 'quinchos': 2, 'remodelaciones': 1})
        self.assertEqual({b['data-filter'] for b in self.catalog.buttons}, {'all','cocinas','banos','quinchos','remodelaciones'})
        self.assertEqual([b['data-filter'] for b in self.catalog.buttons if b['aria-pressed']=='true'], ['all'])
        self.assertEqual(self.catalog.ids['remodelaciones']['data-category'], 'remodelaciones')
        for p in ('/cocinas/index.html','/banos/index.html','/quinchos/index.html',
                  '/remodelaciones-puerto-montt.html','/muebles-a-medida-puerto-montt.html',
                  '/blog/remodelacion-san-francisco-puerto-varas.html','/cotizacion.html','/blog/'):
            self.assertIn(p, self.catalog.links)
        self.assertEqual(self.catalog.ids['pf-count']['role'], 'status')
    def test_image_resources_and_loading_policy(self):
        for i, card in enumerate(self.catalog.cards):
            self.assertEqual(len(card['images']), 1)
            a = card['images'][0]
            self.assertTrue(a['alt'].strip())
            self.assertGreater(int(a['width']), 0)
            self.assertGreater(int(a['height']), 0)
            self.assertEqual(a['decoding'], 'async')
            if i == 0:
                self.assertEqual(a['fetchpriority'], 'high')
            elif i >= 2:
                self.assertEqual(a['loading'], 'lazy')
            paths = [a['src']]
            if 'srcset' in a:
                candidates = [x.strip().split() for x in a['srcset'].split(',')]
                self.assertEqual(len(candidates), 2)
                self.assertEqual(candidates[0][0], a['src'])
                self.assertEqual(candidates[-1][1], a['width']+'w')
                self.assertTrue(a['sizes'])
                paths += [x[0] for x in candidates]
            for path in paths:
                self.assertTrue((ROOT / unquote(path).lstrip('/')).is_file(), path)
    def test_seo_and_consent_contract(self):
        self.assertEqual(self.raw.count('<h1 '),1)
        self.assertIn('Proyectos de remodelación en Puerto Montt y Puerto Varas</h1>',self.raw)
        self.assertIn('rel="canonical" href="'+ORIGIN+'/proyectos.html"',self.raw)
        self.assertIn('src="/analytics-consent.js" defer',self.raw)
        self.assertIn('src="/portfolio.js" defer',self.raw)
        self.assertIn('href="/css/portfolio.css"',self.raw)

if __name__ == '__main__':
    unittest.main()
