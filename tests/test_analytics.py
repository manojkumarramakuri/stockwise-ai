"""Deterministic tests for StockWise AI analytics and input validation.

These tests use generated values only and do not contact a market-data provider.
Run from the repository root with: python -m unittest discover -s tests -v
"""
import unittest
from unittest.mock import patch

import pandas as pd

from live_market import normalize_symbol
from stockwise_crisp_summary import (
    _momentum,
    _pick,
    _score,
    _stability,
    render_five_factor_summary,
)


class SymbolValidationTests(unittest.TestCase):
    def test_nse_symbol(self):
        self.assertEqual(normalize_symbol(" reliance "), "RELIANCE.NS")

    def test_bse_numeric_code(self):
        self.assertEqual(normalize_symbol("500325"), "500325.BO")

    def test_explicit_exchange_and_index_symbols(self):
        for symbol in ("ITC.NS", "500875.BO", "^NSEI"):
            with self.subTest(symbol=symbol):
                self.assertEqual(normalize_symbol(symbol), symbol)

    def test_invalid_symbols_are_rejected(self):
        for symbol in ("", "XYZ/ABC", "A" * 33):
            with self.subTest(symbol=symbol):
                with self.assertRaises(ValueError):
                    normalize_symbol(symbol)


class FactorScoringTests(unittest.TestCase):
    def test_scores_are_not_clamped_to_fabricated_values(self):
        self.assertEqual(_score("4"), 4)
        for value in (None, float("nan"), float("inf"), 0, 6, "unknown"):
            with self.subTest(value=value):
                self.assertIsNone(_score(value))

    def test_pick_skips_invalid_input(self):
        self.assertEqual(_pick({"Momentum": float("nan"), "momentum": 4},
                               "Momentum", "momentum"), 4)
        self.assertIsNone(_pick(None, "Momentum"))

    def test_momentum_uses_actual_history(self):
        self.assertEqual(_momentum(pd.DataFrame({"Close": [100.0] * 20 + [120.0]})), 5)
        self.assertEqual(_momentum(pd.DataFrame({"Close": [100.0] * 20 + [80.0]})), 1)
        self.assertIsNone(_momentum(pd.DataFrame({"Close": [100.0] * 20})))

    def test_stability_handles_constant_prices_and_short_history(self):
        self.assertEqual(_stability(pd.DataFrame({"Close": [100.0] * 61})), 5)
        self.assertIsNone(_stability(pd.DataFrame({"Close": [100.0] * 60})))

    def test_summary_never_invents_missing_fundamental_factors(self):
        history = pd.DataFrame({"Close": [100.0] * 61})
        with patch("stockwise_crisp_summary.st.markdown") as markdown:
            scores = render_five_factor_summary("Synthetic stock", history=history)
        self.assertEqual(scores["Momentum"], 3)
        self.assertEqual(scores["Stability"], 5)
        for factor in ("Value", "Quality", "Sentiment"):
            self.assertIsNone(scores[factor])
        markup = " ".join(str(call.args[0]) for call in markdown.call_args_list)
        self.assertIn("N/A", markup)
        self.assertIn("Estimated from historical prices.", markup)


if __name__ == "__main__":
    unittest.main()
