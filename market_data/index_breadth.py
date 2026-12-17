"""Offline-testable preparation of index membership and quoted market breadth."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

TICKER = re.compile(r"^[A-Z0-9][A-Z0-9&._-]{0,30}$")


def normalize_members(members: pd.DataFrame, symbol_col: str, suffix: str) -> pd.DataFrame:
    result = members.copy()

    def normalize(value):
        if pd.isna(value):
            return None
        # Numeric BSE security codes may arrive as integral floats in CSVs.
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        symbol = str(value).strip().upper()
        if not symbol or not TICKER.fullmatch(symbol):
            return None
        if symbol.endswith((".NS", ".BO")):
            return symbol if symbol.endswith(suffix) else None
        return symbol + suffix

    result["Ticker"] = result[symbol_col].map(normalize)
    return result.dropna(subset=["Ticker"]).drop_duplicates("Ticker", keep="first")


def constituent_snapshot(members: pd.DataFrame, quotes: pd.DataFrame):
    """Only count unique members with finite, positive, dated quote records."""
    columns = ["Ticker", "Price", "Change %", "Session"]
    if quotes.empty or not set(columns).issubset(quotes.columns):
        clean = pd.DataFrame(columns=columns)
    else:
        clean = quotes[columns].copy()
        for col in ("Price", "Change %"):
            clean[col] = pd.to_numeric(clean[col], errors="coerce")
        clean["_date"] = pd.to_datetime(clean["Session"], errors="coerce")
        keep = (np.isfinite(clean["Price"]) & np.isfinite(clean["Change %"]) &
                (clean["Price"] > 0) & clean["_date"].notna())
        clean = (clean.loc[keep].sort_values("_date")
                 .drop_duplicates("Ticker", keep="last").drop(columns="_date"))
    result = members.merge(clean, on="Ticker", how="left")
    valid = result.dropna(subset=["Change %"])
    return result, valid


def breadth_summary(valid: pd.DataFrame):
    changes = valid["Change %"]
    return {
        "advances": int((changes > 0).sum()),
        "declines": int((changes < 0).sum()),
        "unchanged": int((changes == 0).sum()),
    }


def movers(valid: pd.DataFrame, limit: int = 5):
    """Positive moves only are gainers; negative moves only are losers."""
    return (valid.loc[valid["Change %"] > 0].sort_values("Change %", ascending=False).head(limit),
            valid.loc[valid["Change %"] < 0].sort_values("Change %").head(limit))
