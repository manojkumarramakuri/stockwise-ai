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

    def test_only_iso_calendar_sessions_can_contribute_to_breadth(self):
        rows = pd.DataFrame({"Ticker": ["A.NS", "B.NS", "C.NS", "D.NS", "E.NS", "F.NS"]})
        quotes = pd.DataFrame([
            ("A.NS", 100, 1, "2026-01-02"),
            ("B.NS", 100, 1, 123),  # Not a calendar session.
            ("C.NS", 100, 1, "2026-02-30"),
            ("D.NS", 100, 1, "2026-01-02T10:00:00+05:30"),
            ("E.NS", 100, 1, "2026-01"),
            ("F.NS", 100, 1, None),
        ], columns=["Ticker", "Price", "Change %", "Session"])
        merged, valid = constituent_snapshot(rows, quotes)
        self.assertEqual(len(merged), 6)
        self.assertEqual(valid["Ticker"].tolist(), ["A.NS"])
        self.assertEqual(breadth_summary(valid), {"advances": 1, "declines": 0, "unchanged": 0})

    def test_invalid_session_is_rejected_even_without_other_quote_formats(self):
        rows = pd.DataFrame({"Ticker": ["A.NS"]})
        for session in (123, "2026-01-02T10:00:00+05:30", "2026-01", "20260102"):
            with self.subTest(session=session):
                quotes = pd.DataFrame([("A.NS", 100, 1, session)],
                                      columns=["Ticker", "Price", "Change %", "Session"])
                _, valid = constituent_snapshot(rows, quotes)
                self.assertTrue(valid.empty)

    def test_latest_session_ties_keep_last_valid_record(self):
        rows = pd.DataFrame({"Ticker": ["A.NS"]})
        quotes = pd.DataFrame([
            ("A.NS", 101, 1, "2026-01-02"),
            ("A.NS", 99, -1, "2026-01-01"),
            ("A.NS", 102, 2, "2026-01-02"),
            ("A.NS", 0, -100, "2026-01-02"),
        ], columns=["Ticker", "Price", "Change %", "Session"])
        _, valid = constituent_snapshot(rows, quotes)
        self.assertEqual(valid["Price"].tolist(), [102])
        self.assertEqual(valid["Change %"].tolist(), [2])

    def test_missing_quotes_are_not_counted_as_flat(self):
        rows = pd.DataFrame({"Ticker": ["A.NS"]})
        merged, valid = constituent_snapshot(rows, pd.DataFrame())
        self.assertEqual(len(merged), 1)
        self.assertTrue(valid.empty)
        self.assertEqual(breadth_summary(valid), {"advances": 0, "declines": 0, "unchanged": 0})


if __name__ == "__main__":
    unittest.main()
