"""Checks that the single-file browser UI stays self-contained and complete."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML_PATH = ROOT / "web" / "index.html"


class WebStandaloneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = HTML_PATH.read_text(encoding="utf-8")

    def test_file_exists_and_is_single_file(self):
        self.assertGreater(len(self.html), 5000)
        self.assertNotIn("<script src", self.html)
        self.assertNotIn("<link rel=\"stylesheet\"", self.html)
        self.assertNotIn("<link rel='stylesheet'", self.html)

    def test_no_external_assets(self):
        urls = re.findall(r"https?://[^\s\"'<>)]+", self.html)
        allowed_hosts = ("tridrift.com", "github.com", "www.tridrift.com")
        for url in urls:
            host = re.sub(r"^https?://", "", url).split("/")[0].lower()
            self.assertTrue(host in allowed_hosts, "unexpected external URL: %s" % url)

    def test_has_three_calculators(self):
        for marker in (
            'id="panel-liquidation"',
            'id="panel-funding"',
            'id="panel-size"',
            "function calcLiquidation",
            "function calcFunding",
            "function calcPositionSize",
        ):
            self.assertIn(marker, self.html)

    def test_mentions_license_and_disclaimer(self):
        self.assertIn("MIT", self.html)
        self.assertIn("not financial advice", self.html.lower())

    def test_liquidation_formula_matches_python(self):
        # The JS must use the same closed form as risk_toolkit.liquidation:
        #   long  : entry * (1 - 1/leverage) / (1 - mmr)
        #   short : entry * (1 + 1/leverage) / (1 + mmr)
        self.assertIn("1 - 1 / leverage", self.html)
        self.assertIn("1 + 1 / leverage", self.html)
        self.assertIn("1 - mmr", self.html)
        self.assertIn("1 + mmr", self.html)


if __name__ == "__main__":
    unittest.main()
