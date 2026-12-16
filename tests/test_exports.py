import csv
import unittest
from io import StringIO

from core.exports import holdings_csv, transactions_csv


class ExportTests(unittest.TestCase):
    def test_empty_exports_only_have_headers(self):
        for export in (holdings_csv, transactions_csv):
            rows = list(csv.reader(StringIO(export({}))))
            self.assertEqual(len(rows), 1)
            self.assertIn("Symbol", rows[0])

    def test_only_selected_holdings_and_public_columns(self):
        data = {
            "stocks": {"A,B": {"quantity": 2, "buy_price": 50, "notes": "private"}},
            "crypto": {"TEST": {"quantity": 0.25, "currency": "USD"}},
            "api_key": "private",
            "transactions": [{"symbol": "OTHER"}],
        }
        result = holdings_csv(data)
        self.assertNotIn("private", result)
        rows = list(csv.DictReader(StringIO(result)))
        self.assertEqual([r["Symbol"] for r in rows], ["A,B", "TEST"])
        self.assertEqual(rows[0]["Average buy price"], "50")
        self.assertEqual(rows[0]["Currency"], "INR")
        self.assertEqual(rows[1]["Currency"], "USD")
        self.assertEqual(rows[1]["Quantity"], "0.25")

    def test_transaction_fields_and_formula_protection(self):
        entry = {"date": "2026-01-02T12:00:00", "symbol": "=1+1", "type": "BUY",
                 "quantity": 2, "price": 50, "total": 100, "token": "private"}
        result = transactions_csv({"transactions": [entry]})
        self.assertNotIn("private", result)
        row, = csv.DictReader(StringIO(result))
        self.assertEqual(row["Timestamp"], entry["date"])
        self.assertEqual(row["Symbol"], "'=1+1")
        self.assertEqual(row["Total"], "100")
        self.assertEqual(row["Action"], "BUY")
        self.assertEqual(entry["symbol"], "=1+1")

    def test_formula_prefixes_with_and_without_leading_whitespace(self):
        for symbol in ("+1", "-1", "@test", "  +1", "\t-1", " \t@test"):
            with self.subTest(symbol=symbol):
                exports = (
                    holdings_csv({"stocks": {symbol: {}}}),
                    transactions_csv({"transactions": [{"symbol": symbol}]}),
                )
                for result in exports:
                    row, = csv.DictReader(StringIO(result))
                    self.assertEqual(row["Symbol"], "'" + symbol)
