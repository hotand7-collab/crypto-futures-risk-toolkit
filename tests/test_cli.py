"""Smoke tests for the risk_toolkit command line interface."""

import io
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from risk_toolkit.cli import main

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(argv)
    return code, out.getvalue(), err.getvalue()


class CliTests(unittest.TestCase):
    def test_liq_long(self):
        code, out, _ = run_cli(
            ["liq", "--side", "long", "--entry", "50000", "--leverage", "10", "--margin", "1000", "--mmr", "0.4"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Liquidation Price", out)
        self.assertIn("$45,180.72", out)
        self.assertIn("9.64%", out)
        self.assertIn("$10,000.00", out)
        self.assertIn("0.200000", out)
        self.assertIn("LOW", out)

    def test_liq_short_unit_and_risk(self):
        code, out, _ = run_cli(
            ["liq", "--side", "short", "--entry", "50000", "--leverage", "100", "--margin", "500", "--unit", "BTC"]
        )
        self.assertEqual(code, 0)
        self.assertIn("$50,298.80", out)
        self.assertIn("BTC", out)
        self.assertIn("EXTREME", out)

    def test_liq_cross(self):
        code, out, _ = run_cli(
            ["liq", "--entry", "50000", "--leverage", "10", "--margin", "1000", "--mode", "cross", "--wallet", "2000"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Cross", out)
        self.assertIn("$40,160.64", out)

    def test_liq_invalid_returns_2(self):
        code, _, err = run_cli(["liq", "--entry", "50000", "--leverage", "500"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_funding(self):
        code, out, _ = run_cli(["funding", "--notional", "10000", "--rate", "0.01", "--interval", "8", "--days", "7"])
        self.assertEqual(code, 0)
        self.assertIn("Funding Fee", out)
        self.assertIn("+$1.00", out)
        self.assertIn("+$3.00", out)
        self.assertIn("+$90.00", out)
        self.assertIn("+$21.00", out)
        self.assertIn("10.95%", out)

    def test_funding_short_negative_rate(self):
        code, out, _ = run_cli(
            ["funding", "--notional", "10000", "--rate", "-0.02", "--interval", "8", "--days", "1", "--side", "short"]
        )
        self.assertEqual(code, 0)
        self.assertIn("+$2.00", out)
        self.assertIn("+$6.00", out)

    def test_size(self):
        code, out, _ = run_cli(["size", "--balance", "1000", "--risk", "1", "--entry", "50000", "--stop", "49000"])
        self.assertEqual(code, 0)
        self.assertIn("Position Size", out)
        self.assertIn("LONG", out)
        self.assertIn("0.010000 units", out)
        self.assertIn("$500.00", out)
        self.assertIn("$10.00", out)
        self.assertIn("0.50x", out)

    def test_size_exceeds_max_leverage(self):
        code, out, _ = run_cli(["size", "--balance", "1000", "--risk", "50", "--entry", "50000", "--stop", "49990"])
        self.assertEqual(code, 0)
        self.assertIn("EXCEEDS 125x", out)

    def test_size_invalid_returns_2(self):
        code, _, err = run_cli(["size", "--balance", "1000", "--entry", "100", "--stop", "100"])
        self.assertEqual(code, 2)
        self.assertIn("error:", err)

    def test_module_entry_point(self):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
        proc = subprocess.run(
            [sys.executable, "-m", "risk_toolkit", "funding", "--notional", "1000"],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(ROOT),
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Funding Fee", proc.stdout)


if __name__ == "__main__":
    unittest.main()
