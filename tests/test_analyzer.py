import unittest
from unittest.mock import patch

from core import analyzer


class PortfolioSummaryTests(unittest.TestCase):
    def report(self, stock_quote, crypto_quotes):
        data = {
            "stocks": {"TEST": {"quantity": 2, "buy_price": 100}},
            "crypto": {"COIN": {"quantity": 1, "buy_price": 300}},
        }
        with (
            patch.object(analyzer, "load_portfolio", return_value=data),
            patch.object(analyzer.stock_agent, "get_price", return_value=stock_quote),
            patch.object(analyzer.crypto_agent, "get_multiple_prices", return_value=crypto_quotes),
        ):
            return analyzer.get_full_portfolio_data()["summary"]

    def test_stock_quote_missing(self):
        summary = self.report({"error": "Offline"}, [{"symbol": "COIN", "price": 360}])
        self.assertEqual(summary["total_invested"], 500)
        self.assertEqual(summary["total_current_value"], 360)
        self.assertEqual(summary["total_pnl"], 60)
        self.assertEqual(summary["total_pnl_pct"], 20)
        self.assertEqual(summary["unpriced_holdings"], 1)

    def test_crypto_quote_missing(self):
        summary = self.report({"price": 125}, [])
        self.assertEqual(summary["total_invested"], 500)
        self.assertEqual(summary["total_current_value"], 250)
        self.assertEqual(summary["total_pnl"], 50)
        self.assertEqual(summary["total_pnl_pct"], 25)
        self.assertEqual(summary["unpriced_holdings"], 1)

    def test_all_quotes_missing(self):
        summary = self.report({"price": 0}, [])
        self.assertEqual(summary["total_invested"], 500)
        self.assertEqual(summary["unpriced_holdings"], 2)

    def test_all_quotes_available(self):
        summary = self.report({"price": 125}, [{"symbol": "COIN", "price": 360}])
        self.assertEqual(summary["total_invested"], 500)
        self.assertEqual(summary["total_current_value"], 610)
        self.assertEqual(summary["total_pnl"], 110)
        self.assertEqual(summary["total_pnl_pct"], 22)
        self.assertEqual(summary["unpriced_holdings"], 0)
