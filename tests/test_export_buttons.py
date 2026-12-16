import csv
import os
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


class ExportButtonTests(unittest.TestCase):
    def render_exports(self, portfolio):
        app = AppTest.from_file(str(APP))
        app.secrets["GEMINI_API_KEY"] = "synthetic-key"
        st.cache_data.clear()
        st.cache_resource.clear()
        self.addCleanup(st.cache_data.clear)
        self.addCleanup(st.cache_resource.clear)

        with (
            patch.dict(os.environ),
            patch("core.portfolio.load_portfolio", return_value=portfolio),
            patch("core.portfolio.get_transaction_history",
                  return_value=portfolio.get("transactions", [])),
            patch("core.analyzer.get_full_portfolio_data", return_value={}),
            patch("agents.llm_agent.LLMAgent"),
            patch("agents.stock_agent.StockAgent"),
            patch("agents.crypto_agent.CryptoAgent"),
            patch("agents.news_agent.NewsAgent") as news,
            patch.object(st, "download_button", wraps=st.download_button) as downloads,
        ):
            news.return_value.get_crypto_news.return_value = []
            news.return_value.get_market_news.return_value = []
            app.run()
        self.assertFalse(app.exception)
        buttons = {element.proto.label: element.proto
                   for element in app.sidebar.get("download_button")}
        self.assertEqual(set(buttons), {
            "Download holdings CSV", "Download transactions CSV"
        })
        payloads = {}
        for call in downloads.call_args_list:
            label, data = call.args
            payloads[label] = list(csv.DictReader(StringIO(data)))
        return buttons, payloads

    def test_downloads_are_disabled_for_an_empty_portfolio(self):
        buttons, payloads = self.render_exports({})
        for label, button in buttons.items():
            self.assertTrue(button.disabled, label)
            self.assertEqual(payloads[label], [])

    def test_downloads_are_enabled_and_receive_synthetic_csv_rows(self):
        buttons, payloads = self.render_exports({
            "stocks": {"TEST": {"quantity": 2, "buy_price": 50}},
            "transactions": [
                {"symbol": "TEST", "type": "BUY", "quantity": 2,
                 "price": 50, "date": "2026-01-02T12:00:00"},
            ],
        })
        for label, button in buttons.items():
            self.assertFalse(button.disabled, label)
            self.assertTrue(button.url, label)
        holding, = payloads["Download holdings CSV"]
        transaction, = payloads["Download transactions CSV"]
        self.assertEqual((holding["Symbol"], holding["Average buy price"]), ("TEST", "50"))
        self.assertEqual((transaction["Symbol"], transaction["Timestamp"]),
                         ("TEST", "2026-01-02T12:00:00"))
