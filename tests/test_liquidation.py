"""Unit tests for risk_toolkit.liquidation."""

import unittest

from risk_toolkit import estimate_liquidation, liquidation_price, risk_level


class LiquidationPriceTests(unittest.TestCase):
    def test_long_10x(self):
        # 50,000 * (1 - 1/10) / (1 - 0.004) = 45,180.7229
        price = liquidation_price(50_000, 10, "long", 0.004)
        self.assertAlmostEqual(price, 45_180.722891566265, places=8)

    def test_short_10x(self):
        # 50,000 * (1 + 1/10) / (1 + 0.004) = 54,780.8765
        price = liquidation_price(50_000, 10, "short", 0.004)
        self.assertAlmostEqual(price, 54_780.87649402391, places=8)

    def test_long_100x(self):
        price = liquidation_price(50_000, 100, "long", 0.004)
        self.assertAlmostEqual(price, 49_698.79518072289, places=8)

    def test_one_x_long_cannot_be_liquidated_by_price(self):
        self.assertEqual(liquidation_price(50_000, 1, "long", 0.004), 0.0)

    def test_one_x_short(self):
        price = liquidation_price(50_000, 1, "short", 0.004)
        self.assertAlmostEqual(price, 50_000 * 2 / 1.004, places=8)

    def test_zero_mmr_is_symmetric(self):
        long_liq = liquidation_price(50_000, 10, "long", 0.0)
        short_liq = liquidation_price(50_000, 10, "short", 0.0)
        self.assertAlmostEqual(long_liq, 45_000.0, places=8)
        self.assertAlmostEqual(short_liq, 55_000.0, places=8)

    def test_direction_matters(self):
        self.assertLess(liquidation_price(2_000, 20, "long"), 2_000)
        self.assertGreater(liquidation_price(2_000, 20, "short"), 2_000)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            liquidation_price(0, 10)
        with self.assertRaises(ValueError):
            liquidation_price(-1, 10)
        with self.assertRaises(ValueError):
            liquidation_price(50_000, 0.5)
        with self.assertRaises(ValueError):
            liquidation_price(50_000, 126)
        with self.assertRaises(ValueError):
            liquidation_price(50_000, 10, "up")
        with self.assertRaises(ValueError):
            liquidation_price(50_000, 10, "long", -0.01)
        with self.assertRaises(ValueError):
            liquidation_price(50_000, 10, "long", 1.0)

    def test_leverage_boundaries_are_accepted(self):
        self.assertGreater(liquidation_price(50_000, 1, "short"), 50_000)
        self.assertGreater(liquidation_price(50_000, 125, "long"), 0)
        self.assertLess(liquidation_price(50_000, 125, "long"), 50_000)


class EstimateLiquidationTests(unittest.TestCase):
    def test_long_result_fields(self):
        r = estimate_liquidation(50_000, 10, "long", position_margin=1_000, maintenance_margin_rate=0.004)
        self.assertEqual(r.side, "long")
        self.assertEqual(r.margin_mode, "isolated")
        self.assertAlmostEqual(r.notional, 10_000.0)
        self.assertAlmostEqual(r.quantity, 0.2)
        self.assertAlmostEqual(r.liquidation_price, 45_180.722891566265, places=8)
        self.assertAlmostEqual(r.distance_to_liquidation_pct, 9.63855421686747, places=8)
        self.assertAlmostEqual(r.wallet_balance, 1_000.0)

    def test_short_result_fields(self):
        r = estimate_liquidation(50_000, 10, "short", position_margin=1_000, maintenance_margin_rate=0.004)
        self.assertAlmostEqual(r.liquidation_price, 54_780.87649402391, places=8)
        self.assertAlmostEqual(r.distance_to_liquidation_pct, 9.561752988047808, places=8)

    def test_equity_equals_maintenance_margin_at_liquidation(self):
        cases = [
            ("long", 50_000, 10, 1_000, 0.004),
            ("short", 50_000, 10, 1_000, 0.004),
            ("long", 2_345.67, 25, 350, 0.005),
            ("short", 0.4321, 3, 50, 0.01),
            ("long", 100, 125, 200, 0.004),
            ("short", 68_000, 50, 800, 0.004),
        ]
        for side, entry, leverage, margin, mmr in cases:
            with self.subTest(side=side, entry=entry, leverage=leverage):
                r = estimate_liquidation(entry, leverage, side, position_margin=margin, maintenance_margin_rate=mmr)
                pnl = r.quantity * (r.liquidation_price - entry) if side == "long" else r.quantity * (entry - r.liquidation_price)
                equity = margin + pnl
                self.assertAlmostEqual(equity, r.maintenance_margin_usd, places=6)
                self.assertAlmostEqual(r.maintenance_margin_usd, r.liquidation_price * r.quantity * mmr, places=6)

    def test_matches_simple_liquidation_price(self):
        r = estimate_liquidation(50_000, 10, "long", position_margin=1_000, maintenance_margin_rate=0.004)
        self.assertAlmostEqual(r.liquidation_price, liquidation_price(50_000, 10, "long", 0.004), places=10)

    def test_cross_without_extra_collateral_equals_isolated(self):
        iso = estimate_liquidation(50_000, 10, "long", position_margin=1_000, margin_mode="isolated")
        cross = estimate_liquidation(50_000, 10, "long", position_margin=1_000, margin_mode="cross")
        self.assertAlmostEqual(iso.liquidation_price, cross.liquidation_price, places=10)
        self.assertAlmostEqual(iso.distance_to_liquidation_pct, cross.distance_to_liquidation_pct, places=10)
        self.assertEqual(cross.margin_mode, "cross")

    def test_cross_with_extra_collateral_pushes_liquidation_further(self):
        r = estimate_liquidation(50_000, 10, "long", position_margin=1_000, margin_mode="cross", wallet_balance=2_000)
        self.assertAlmostEqual(r.liquidation_price, 8_000 / 0.1992, places=8)
        self.assertAlmostEqual(r.distance_to_liquidation_pct, (50_000 - r.liquidation_price) / 50_000 * 100, places=10)
        self.assertEqual(r.wallet_balance, 2_000)
        self.assertGreater(r.distance_to_liquidation_pct, 15.0)

    def test_cross_short_with_extra_collateral(self):
        r = estimate_liquidation(50_000, 10, "short", position_margin=1_000, margin_mode="cross", wallet_balance=2_000)
        self.assertAlmostEqual(r.liquidation_price, 12_000 / 0.2008, places=8)

    def test_cross_wallet_below_margin_is_rejected(self):
        with self.assertRaises(ValueError):
            estimate_liquidation(50_000, 10, "long", position_margin=1_000, margin_mode="cross", wallet_balance=500)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            estimate_liquidation(50_000, 10, "long", position_margin=0)
        with self.assertRaises(ValueError):
            estimate_liquidation(50_000, 10, "long", margin_mode="portfolio")
        with self.assertRaises(ValueError):
            estimate_liquidation(50_000, 10, "sideways")

    def test_risk_levels(self):
        self.assertEqual(risk_level(0.5), "extreme")
        self.assertEqual(risk_level(0.99), "extreme")
        self.assertEqual(risk_level(1.0), "high")
        self.assertEqual(risk_level(2.99), "high")
        self.assertEqual(risk_level(3.0), "moderate")
        self.assertEqual(risk_level(7.99), "moderate")
        self.assertEqual(risk_level(8.0), "low")

    def test_result_risk_level_property(self):
        r = estimate_liquidation(50_000, 100, "long", position_margin=1_000)
        self.assertEqual(r.risk_level, "extreme")
        r2 = estimate_liquidation(50_000, 10, "long", position_margin=1_000)
        self.assertEqual(r2.risk_level, "low")

    def test_distance_is_higher_for_lower_leverage(self):
        low = estimate_liquidation(50_000, 3, "long", position_margin=1_000)
        high = estimate_liquidation(50_000, 20, "long", position_margin=1_000)
        self.assertGreater(low.distance_to_liquidation_pct, high.distance_to_liquidation_pct)


if __name__ == "__main__":
    unittest.main()
