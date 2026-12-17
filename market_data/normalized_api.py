"""Read-only FastAPI router for normalized StockWise market-data records."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from fastapi import APIRouter, HTTPException, Query

router = APIRouter(prefix="/api/market-data", tags=["Market data"])
DB = Path(os.getenv("STOCKWISE_MARKET_DB", "data/stockwise_market.db"))


def db():
    if not DB.is_file():
        raise HTTPException(status_code=503, detail="Market database not available.")
    c = sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True, timeout=15)
    c.row_factory = sqlite3.Row
    return c


def has(c, t):
    return c.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)
    ).fetchone() is not None


def rows(c, sql, args=()):
    return [dict(x) for x in c.execute(sql, args).fetchall()]


def _sources(c):
    return rows(c, "SELECT source,status,records,message,updated_at FROM source_status ORDER BY source") if has(c, "source_status") else []


def _filter_where(filters):
    clauses, args = [], []
    for column, value in filters:
        if value.strip():
            clauses.append(f"{column} LIKE ?")
            args.append(f"%{value.strip()}%")
    return (" WHERE " + " AND ".join(clauses) if clauses else ""), tuple(args)


def _page(c, table, columns, where, args, order, limit, offset):
    if not has(c, table):
        return {"total": 0, "items": [], "limit": limit, "offset": offset}
    total = c.execute(f"SELECT COUNT(*) FROM {table}" + where, args).fetchone()[0]
    items = rows(c, f"SELECT {columns} FROM {table}" + where +
                 f" ORDER BY {order} LIMIT ? OFFSET ?", args + (limit, offset))
    return {"total": total, "items": items, "limit": limit, "offset": offset}


def _parse_payload(items):
    for item in items:
        try:
            item["payload"] = json.loads(item["payload"])
        except (ValueError, TypeError):
            pass


@router.get("/status")
def status():
    with closing(db()) as c:
        names = ("mf_schemes", "mf_nav", "fno_files", "fno_rows", "ipo_records")
        counts = {n: (c.execute(f"SELECT COUNT(*) FROM {n}").fetchone()[0] if has(c, n) else 0) for n in names}
        return {"counts": counts, "sources": _sources(c)}


@router.get("/sources")
def sources():
    with closing(db()) as c:
        return {"sources": _sources(c)}


@router.get("/mutual-funds")
def mutual_funds(q: str = Query("", max_length=120),
                 category: str = Query("", max_length=80),
                 fund_house: str = Query("", max_length=120),
                 limit: int = Query(50, ge=1, le=200),
                 offset: int = Query(0, ge=0)):
    where, args = _filter_where((("scheme_category", category), ("fund_house", fund_house)))
    if q.strip():
        term = f"%{q.strip()}%"
        where += (" AND " if where else " WHERE ") + "(scheme_name LIKE ? OR scheme_code LIKE ?)"
        args += (term, term)
    with closing(db()) as c:
        # Keep the current public response columns compatible with existing clients.
        result = _page(c, "mf_schemes",
                       "scheme_code,scheme_name,fund_house,scheme_type,scheme_category",
                       where, args, "scheme_name,scheme_code", limit, offset)
        nav_available = has(c, "mf_nav")
        for item in result["items"]:
            n = c.execute(
                "SELECT nav,nav_date,source FROM mf_nav WHERE scheme_code=? ORDER BY nav_date DESC LIMIT 1",
                (item["scheme_code"],)
            ).fetchone() if nav_available else None
            item["latest_nav"] = dict(n) if n else None
        return result


@router.get("/mutual-funds/{scheme_code}/nav")
def nav_history(scheme_code: str, limit: int = Query(365, ge=1, le=5000)):
    with closing(db()) as c:
        items = rows(c, "SELECT nav_date,nav,source FROM mf_nav WHERE scheme_code=? ORDER BY nav_date DESC LIMIT ?",
                     (scheme_code, limit)) if has(c, "mf_nav") else []
        return {"scheme_code": scheme_code, "items": items, "count": len(items)}


@router.get("/fno")
def fno(segment: str = Query("", max_length=40),
        limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    where, args = _filter_where((("segment", segment),))
    with closing(db()) as c:
        result = _page(c, "fno_rows", "filename,segment,row_number,payload,imported_at",
                       where, args, "imported_at DESC,filename,row_number", limit, offset)
        _parse_payload(result["items"])
        return result


@router.get("/ipos")
def ipos(source: str = Query("", max_length=80),
         limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0)):
    where, args = _filter_where((("source", source),))
    with closing(db()) as c:
        result = _page(c, "ipo_records", "source,source_url,table_number,row_number,payload,captured_at",
                       where, args, "captured_at DESC,source,table_number,row_number", limit, offset)
        _parse_payload(result["items"])
        return result
