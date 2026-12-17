"""Offline tests for the optional BSE history API; no network calls."""
import os
import unittest
from unittest.mock import Mock, patch

import pandas as pd
import requests

from market_data.history_client import fetch_bse_history

ROW = dict(Date="2026-11-24", Open=100, High=105, Low=98, Close=104, Volume=300)


class HistoryClientTests(unittest.TestCase):
    @patch("market_data.history_client.requests.get")
    def test_no_request_if_unconfigured_or_not_bse(self, get):
        with patch.dict(os.environ, {"STOCKWISE_API_BASE": ""}):
            self.assertTrue(fetch_bse_history("500325.BO", "1mo", "1d").empty)
        with patch.dict(os.environ, {"STOCKWISE_API_BASE": "http://127.0.0.1:8000"}):
            self.assertTrue(fetch_bse_history("RELIANCE.NS", "1mo", "1d").empty)
        get.assert_not_called()

    @patch("market_data.history_client.requests.get")
    def test_valid_data_is_parsed_sorted_and_labeled(self, get):
        response = Mock()
        response.json.return_value = {"symbol": "500325.BO", "data": [
            ROW, dict(ROW, Date="2026-11-23", Close="101"),
            dict(ROW, Date="bad-date"), dict(ROW, Close=0),
        ]}
        get.return_value = response
        with patch.dict(os.environ, {"STOCKWISE_API_BASE": "http://127.0.0.1:8000/"}):
            frame = fetch_bse_history("500325.BO", "1mo", "1d")
        self.assertEqual(list(frame["Close"]), [101, 104])
        self.assertEqual(frame.index[0], pd.Timestamp("2026-11-23"))
        self.assertEqual(frame.attrs["source"], "StockWise API")
        get.assert_called_once_with("http://127.0.0.1:8000/api/history/500325.BO",
                                    params={"period": "1mo", "interval": "1d"}, timeout=(1, 4))

    @patch("market_data.history_client.requests.get")
    def test_wrong_symbol_or_incomplete_data_returns_empty(self, get):
        response = Mock()
        get.return_value = response
        with patch.dict(os.environ, {"STOCKWISE_API_BASE": "http://127.0.0.1:8000"}):
            for payload in ({"symbol": "OTHER.BO", "data": [ROW]},
                            {"data": [{"Date": ROW["Date"], "Close": 104}]},
                            {"data": None}, {"data": [dict(ROW, Close=float("inf"))]}):
                response.json.return_value = payload
                self.assertTrue(fetch_bse_history("500325.BO", "1mo", "1d").empty)

    @patch("market_data.history_client.requests.get", side_effect=requests.Timeout)
    def test_timeout_returns_empty_for_normal_fallback(self, get):
        with patch.dict(os.environ, {"STOCKWISE_API_BASE": "http://127.0.0.1:8000"}):
            self.assertTrue(fetch_bse_history("500325.BO", "1mo", "1d").empty)


if __name__ == "__main__":
    unittest.main()
