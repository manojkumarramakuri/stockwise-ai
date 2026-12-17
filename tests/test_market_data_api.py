"""Offline API tests: temporary SQLite data only; no external market requests."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from market_data import normalized_api


class MarketDataApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        path = Path(self.temp.name) / "market.db"
        with sqlite3.connect(path) as conn:
            conn.executescript("""
            CREATE TABLE mf_schemes (scheme_code TEXT, scheme_name TEXT, fund_house TEXT, scheme_type TEXT, scheme_category TEXT);
            INSERT INTO mf_schemes VALUES ('1','Alpha Equity','A','Open','Equity'),('2','Beta Debt','B','Open','Debt');
            CREATE TABLE mf_nav (scheme_code TEXT,nav_date TEXT,nav REAL,source TEXT);
            INSERT INTO mf_nav VALUES ('1','2026-01-01',10,'demo'),('1','2026-01-02',11,'demo');
            CREATE TABLE fno_rows (filename TEXT,segment TEXT,row_number INTEGER,payload TEXT,imported_at TEXT);
            INSERT INTO fno_rows VALUES ('test','FO',1,'{"value": 1}','2026-01-01'),('test','FO',2,'{"value": 2}','2026-01-01'),('test','OTHER',3,'{}','2026-01-01');
            CREATE TABLE ipo_records (source TEXT,source_url TEXT,table_number INTEGER,row_number INTEGER,payload TEXT,captured_at TEXT);
            INSERT INTO ipo_records VALUES ('NSE','https://example.invalid',1,1,'{}','2026-01-01'),('BSE','https://example.invalid',1,2,'{}','2026-01-01');
            CREATE TABLE source_status (source TEXT,status TEXT,records INTEGER,message TEXT,updated_at TEXT);
            INSERT INTO source_status VALUES ('demo','SUCCESS',2,'synthetic','2026-01-01');
            """)
        conn.close()
        p = patch.object(normalized_api, "DB", path)
        p.start()
        self.addCleanup(p.stop)
        app = FastAPI()
        app.include_router(normalized_api.router)
        self.client = TestClient(app)

    def get(self, route, params=None):
        r = self.client.get("/api/market-data/" + route, params=params)
        self.assertEqual(r.status_code, 200)
        return r.json()

    def test_mutual_fund_filters_and_latest_nav(self):
        result = self.get("mutual-funds", {"category": "Equity", "fund_house": "A"})
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["latest_nav"]["nav"], 11)
        self.assertEqual(self.get("mutual-funds", {"q": "' OR 1=1 --"})["total"], 0)

    def test_fno_pagination_counts_all_matching_rows(self):
        data = self.get("fno", {"segment": "FO", "limit": 1, "offset": 1})
        self.assertEqual(data["total"], 2)
        self.assertEqual(data["items"][0]["payload"], {"value": 2})

    def test_ipo_source_and_health(self):
        self.assertEqual(self.get("ipos", {"source": "BSE"})["total"], 1)
        self.assertEqual(self.get("sources")["sources"][0]["status"], "SUCCESS")
        self.assertEqual(self.get("status")["counts"]["fno_rows"], 3)

    def test_missing_database_returns_503(self):
        with patch.object(normalized_api, "DB", Path(self.temp.name) / "missing.db"):
            self.assertEqual(self.client.get("/api/market-data/status").status_code, 503)


if __name__ == "__main__":
    unittest.main()
