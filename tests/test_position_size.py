"""Unit tests for risk_toolkit.position_size."""

import unittest

from risk_toolkit import position_size


class PositionSizeTests(unittest.TestCase):
    def test_long_basic(self):
        r = position_size(1_000, 1, 50_000, 49_000)
        self.assertEqual(r.direction, "long")
        self.assertAlmostEqual(r.risk_amount, 10.0)
        self.assertAlmostEqual(r.stop_distance, 1_000.0)
        self.assertAlmostEqual(r.stop_distance_pct, 2.0)
        self.assertAlmostEqual(r.quantity, 0.01)
        self.assertAlmostEqual(r.notional, 500.0)
        self.assertAlmostEqual(r.max_loss, 10.0)
        self.assertAlmostEqual(r.suggested_leverage, 0.5)
        self.assertFalse(r.exceeds_max_leverage)

    def test_short_basic(self):
        r = position_size(10_000, 2, 2_000, 2_100)
        self.assertEqual(r.direction, "short")
        self.assertAlmostEqual(r.risk_amount, 200.0)
        self.assertAlmostEqual(r.stop_distance, 100.0)
        self.assertAlmostEqual(r.stop_distance_pct, 5.0)
        self.assertAlmostEqual(r.quantity, 2.0)
        self.assertAlmostEqual(r.notional, 4_000.0)
        self.assertAlmostEqual(r.max_loss, 200.0)
        self.assertAlmostEqual(r.suggested_leverage, 0.4)

    def test_max_loss_equals_risk_amount(self):
        cases = [
            (1_000, 1, 50_000, 49_000),
            (2_500, 0.5, 3_400, 3_570),
            (500, 3, 0.085, 0.081),
            (12_345.67, 1.25, 61_000, 59_500),
        ]
        for balance, risk, entry, stop in cases:
            with self.subTest(balance=balance, entry=entry):
                r = position_size(balance, risk, entry, stop)
                self.assertAlmostEqual(r.max_loss, r.risk_amount, places=9)
                self.assertAlmostEqual(r.max_loss, r.quantity * r.stop_distance, places=9)
                self.assertAlmostEqual(r.notional, r.quantity * r.entry_price, places=9)
                self.assertAlmostEqual(r.suggested_leverage, r.notional / balance, places=9)

    def test_leverage_ten(self):
        r = position_size(1_000, 1, 50_000, 49_950)
        self.assertAlmostEqual(r.stop_distance, 50.0)
        self.assertAlmostEqual(r.quantity, 0.2)
        self.assertAlmostEqual(r.notional, 10_000.0)
        self.assertAlmostEqual(r.suggested_leverage, 10.0)
        self.assertFalse(r.exceeds_max_leverage)

    def test_exceeds_max_leverage(self):
        r = position_size(1_000, 50, 50_000, 49_990)
        self.assertAlmostEqual(r.suggested_leverage, 2_500.0)
        self.assertTrue(r.exceeds_max_leverage)

    def test_boundary_at_max_leverage(self):
        # notional == balance * 125 exactly
        r = position_size(1_000, 5, 50_000, 49_980)
        self.assertAlmostEqual(r.suggested_leverage, 125.0)
        self.assertFalse(r.exceeds_max_leverage)

    def test_custom_max_leverage(self):
        r = position_size(1_000, 1, 50_000, 49_900, max_leverage=5)
        self.assertAlmostEqual(r.suggested_leverage, 5.0)
        self.assertFalse(r.exceeds_max_leverage)
        r2 = position_size(1_000, 2, 50_000, 49_900, max_leverage=5)
        self.assertTrue(r2.exceeds_max_leverage)

    def test_direction_is_inferred_from_the_stop(self):
        self.assertEqual(position_size(1_000, 1, 100, 99).direction, "long")
        self.assertEqual(position_size(1_000, 1, 100, 101).direction, "short")

    def test_fractional_risk_percent(self):
        r = position_size(4_000, 0.25, 25_000, 24_500)
        self.assertAlmostEqual(r.risk_amount, 10.0)
        self.assertAlmostEqual(r.quantity, 0.02)
        self.assertAlmostEqual(r.notional, 500.0)
        self.assertAlmostEqual(r.suggested_leverage, 0.125)

    def test_stop_distance_percent(self):
        r = position_size(1_000, 1, 100, 90)
        self.assertAlmostEqual(r.stop_distance_pct, 10.0)
        r2 = position_size(1_000, 1, 100, 110)
        self.assertAlmostEqual(r2.stop_distance_pct, 10.0)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            position_size(0, 1, 100, 99)
        with self.assertRaises(ValueError):
            position_size(-5, 1, 100, 99)
        with self.assertRaises(ValueError):
            position_size(1_000, 0, 100, 99)
        with self.assertRaises(ValueError):
            position_size(1_000, 101, 100, 99)
        with self.assertRaises(ValueError):
            position_size(1_000, 1, 0, 99)
        with self.assertRaises(ValueError):
            position_size(1_000, 1, 100, 0)
        with self.assertRaises(ValueError):
            position_size(1_000, 1, 100, 100)
        with self.assertRaises(ValueError):
            position_size(1_000, 1, 100, 99, max_leverage=0.5)


if __name__ == "__main__":
    unittest.main()
