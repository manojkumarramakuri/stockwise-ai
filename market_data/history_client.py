"""Optional, bounded history lookup for BSE symbols through the StockWise API.

Set STOCKWISE_API_BASE to the URL of a compatible, running backend. If it is
unset, unreachable, or returns unusable OHLCV data, callers may use their
normal provider fallback. No request is made merely by importing this module.
"""
from __future__ import annotations

import os
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests

COLUMNS = ["Open", "High", "Low", "Close", "Volume"]


def fetch_bse_history(symbol: str, period: str, interval: str) -> pd.DataFrame:
    base = os.getenv("STOCKWISE_API_BASE", "").strip().rstrip("/")
    if not base or not symbol.upper().endswith(".BO"):
        return pd.DataFrame()

    try:
        response = requests.get(
            f"{base}/api/history/{quote(symbol, safe='')}",
            params={"period": period, "interval": interval},
            timeout=(1, 4),
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            return pd.DataFrame()
        returned_symbol = payload.get("symbol")
        if returned_symbol is not None and str(returned_symbol).upper() != symbol.upper():
            return pd.DataFrame()
        frame = pd.DataFrame(payload["data"])
        if not {"Date", *COLUMNS}.issubset(frame.columns):
            return pd.DataFrame()

        def parse_date(value):
            if not isinstance(value, str):
                return pd.NaT
            stamp = pd.to_datetime(value, errors="coerce")
            if pd.isna(stamp):
                return pd.NaT
            return stamp.tz_localize(None) if stamp.tzinfo is not None else stamp

        frame["Date"] = frame["Date"].map(parse_date)
        for column in COLUMNS:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        valid = frame["Date"].notna() & np.isfinite(frame[COLUMNS]).all(axis=1)
        valid &= (frame[["Open", "High", "Low", "Close"]] > 0).all(axis=1)
        valid &= (frame["Volume"] >= 0) & (frame["High"] >= frame["Low"])
        valid &= frame["Open"].between(frame["Low"], frame["High"])
        valid &= frame["Close"].between(frame["Low"], frame["High"])
        result = frame.loc[valid, ["Date", *COLUMNS]].set_index("Date").sort_index()
        result = result.loc[~result.index.duplicated(keep="last")]
        if not result.empty:
            result.attrs["source"] = "StockWise API"
        return result
    except (requests.RequestException, ValueError, TypeError, KeyError):
        return pd.DataFrame()
