"""Unit tests for risk_toolkit.funding."""

import unittest

from risk_toolkit import funding_fee


class FundingFeeTests(unittest.TestCase):
    def test_default_8h_long(self):
        r = funding_fee(10_000, 0.01, 8, 1, "long")
        self.assertAlmostEqual(r.payment_per_interval, 1.0)
        self.assertAlmostEqual(r.cost_per_day, 3.0)
        self.assertAlmostEqual(r.cost_per_month, 90.0)
        self.assertAlmostEqual(r.holding_period_cost, 3.0)
        self.assertAlmostEqual(r.holding_period_pct, 0.03)
        self.assertAlmostEqual(r.annualized_cost, 1_095.0)
        self.assertAlmostEqual(r.annualized_pct, 10.95)

    def test_short_receives_positive_funding(self):
        r = funding_fee(10_000, 0.01, 8, 1, "short")
        self.assertAlmostEqual(r.payment_per_interval, -1.0)
        self.assertAlmostEqual(r.cost_per_day, -3.0)
        self.assertAlmostEqual(r.annualized_pct, -10.95)

    def test_negative_rate_pays_the_long(self):
        r = funding_fee(10_000, -0.02, 8, 1, "long")
        self.assertAlmostEqual(r.payment_per_interval, -2.0)
        self.assertAlmostEqual(r.cost_per_day, -6.0)
        self.assertAlmostEqual(r.annualized_pct, -21.9)

    def test_negative_rate_costs_the_short(self):
        r = funding_fee(10_000, -0.02, 8, 1, "short")
        self.assertAlmostEqual(r.payment_per_interval, 2.0)
        self.assertAlmostEqual(r.annualized_pct, 21.9)

    def test_seven_day_holding_period(self):
        r = funding_fee(10_000, 0.01, 8, 7, "long")
        self.assertAlmostEqual(r.holding_period_cost, 21.0)
        self.assertAlmostEqual(r.holding_period_pct, 0.21)
        self.assertAlmostEqual(r.annualized_cost, 1_095.0)

    def test_one_hour_interval(self):
        r = funding_fee(10_000, 0.01, 1, 1, "long")
        self.assertAlmostEqual(r.cost_per_day, 24.0)
        self.assertAlmostEqual(r.cost_per_month, 720.0)
        self.assertAlmostEqual(r.annualized_cost, 8_760.0)
        self.assertAlmostEqual(r.annualized_pct, 87.6)

    def test_two_hour_interval(self):
        r = funding_fee(10_000, 0.01, 2, 1, "long")
        self.assertAlmostEqual(r.cost_per_day, 12.0)
        self.assertAlmostEqual(r.annualized_pct, 43.8)

    def test_four_hour_interval(self):
        r = funding_fee(10_000, 0.01, 4, 1, "long")
        self.assertAlmostEqual(r.cost_per_day, 6.0)
        self.assertAlmostEqual(r.annualized_cost, 2_190.0)
        self.assertAlmostEqual(r.annualized_pct, 21.9)

    def test_zero_holding_days(self):
        r = funding_fee(10_000, 0.01, 8, 0, "long")
        self.assertEqual(r.holding_period_cost, 0.0)
        self.assertEqual(r.holding_period_pct, 0.0)
        self.assertAlmostEqual(r.cost_per_day, 3.0)

    def test_zero_rate_is_free(self):
        r = funding_fee(10_000, 0.0, 8, 30, "long")
        self.assertEqual(r.payment_per_interval, 0.0)
        self.assertEqual(r.cost_per_month, 0.0)
        self.assertEqual(r.annualized_pct, 0.0)

    def test_large_notional_small_rate(self):
        r = funding_fee(50_000, 0.005, 8, 3, "long")
        self.assertAlmostEqual(r.payment_per_interval, 2.5)
        self.assertAlmostEqual(r.cost_per_day, 7.5)
        self.assertAlmostEqual(r.holding_period_cost, 22.5)

    def test_monthly_is_thirty_days(self):
        r = funding_fee(1_000, 0.01, 8, 1, "long")
        self.assertAlmostEqual(r.cost_per_month, r.cost_per_day * 30.0)

    def test_rejects_bad_inputs(self):
        with self.assertRaises(ValueError):
            funding_fee(0)
        with self.assertRaises(ValueError):
            funding_fee(-100)
        with self.assertRaises(ValueError):
            funding_fee(10_000, 0.01, 0)
        with self.assertRaises(ValueError):
            funding_fee(10_000, 0.01, 8, -1)
        with self.assertRaises(ValueError):
            funding_fee(10_000, 0.01, 8, 1, "sideways")


if __name__ == "__main__":
    unittest.main()
