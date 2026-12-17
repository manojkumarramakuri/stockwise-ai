"""Synthetic membership and breadth tests; no quote provider calls."""
import unittest
import pandas as pd
from market_data.index_breadth import normalize_members, constituent_snapshot, breadth_summary, movers


class IndexBreadthTests(unittest.TestCase):
    def test_member_normalization_drops_blank_duplicates_and_wrong_exchange(self):
        rows = pd.DataFrame({"Symbol": ["AAA", " aaa.NS ", None, "", "EX.BO", "BBB"]})
        result = normalize_members(rows, "Symbol", ".NS")
        self.assertEqual(result["Ticker"].tolist(), ["AAA.NS", "BBB.NS"])

    def test_only_unique_valid_dated_quotes_count(self):
        rows = pd.DataFrame({"Ticker": ["A.NS", "B.NS", "C.NS", "D.NS"]})
        quotes = pd.DataFrame([
            ("A.NS", 100, -1, "2026-01-01"),
            ("A.NS", 102, 2, "2026-01-02"),
            ("B.NS", 98, -2, "2026-01-02"),
            ("C.NS", 50, 0, "2026-01-02"),
            ("D.NS", 50, float("inf"), "2026-01-02"),
            ("X.NS", 40, 10, "2026-01-02"),
        ], columns=["Ticker", "Price", "Change %", "Session"])
        merged, valid = constituent_snapshot(rows, quotes)
        self.assertEqual(len(merged), 4)
        self.assertEqual(len(valid), 3)
        self.assertEqual(breadth_summary(valid), {"advances": 1, "declines": 1, "unchanged": 1})
        gainers, losers = movers(valid)
        self.assertEqual(gainers["Ticker"].tolist(), ["A.NS"])
        self.assertEqual(losers["Ticker"].tolist(), ["B.NS"])

    def test_missing_quotes_are_not_counted_as_flat(self):
        rows = pd.DataFrame({"Ticker": ["A.NS"]})
        merged, valid = constituent_snapshot(rows, pd.DataFrame())
        self.assertEqual(len(merged), 1)
        self.assertTrue(valid.empty)
        self.assertEqual(breadth_summary(valid), {"advances": 0, "declines": 0, "unchanged": 0})


if __name__ == "__main__":
    unittest.main()
