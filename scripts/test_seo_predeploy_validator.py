import unittest
from seo_predeploy_validator import blocks_indexing

class RobotsTests(unittest.TestCase):
    def test_blocking(self):
        for value in ("none", "follow, none", " NOINDEX ", "index, NOINDEX"):
            with self.subTest(value=value):
                self.assertTrue(blocks_indexing([value]))

    def test_nonblocking(self):
        for value in ("index, follow", "nofollow", "max-snippet:0", ""):
            with self.subTest(value=value):
                self.assertFalse(blocks_indexing([value]))

if __name__ == "__main__":
    unittest.main()
