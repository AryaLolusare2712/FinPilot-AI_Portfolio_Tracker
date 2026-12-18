import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core import portfolio


class PortfolioFileTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "portfolio.json"
        file_patch = patch.object(portfolio, "PORTFOLIO_FILE", str(self.path))
        file_patch.start()
        self.addCleanup(file_patch.stop)

    def test_mutations_leave_invalid_json_in_place(self):
        for mutation in (
            lambda: portfolio.add_holding("stocks", "TEST", 1, 10),
            lambda: portfolio.remove_holding("stocks", "TEST"),
            lambda: portfolio.update_holding("stocks", "TEST", quantity=2),
            portfolio.clear_portfolio,
            lambda: portfolio.save_portfolio({}),
        ):
            with self.subTest(mutation=mutation):
                self.path.write_bytes(b"{invalid json")
                with self.assertRaisesRegex(RuntimeError, "Repair or restore"):
                    mutation()
                self.assertEqual(self.path.read_bytes(), b"{invalid json")

    def test_write_does_not_replace_file_after_read_error(self):
        original = b'{"stocks": {}, "crypto": {}, "transactions": []}'
        self.path.write_bytes(original)
        with patch("core.portfolio.open", side_effect=PermissionError("read denied")) as opened:
            with self.assertRaisesRegex(RuntimeError, "Repair or restore"):
                portfolio.add_holding("stocks", "TEST", 1, 10)
        self.assertEqual(opened.call_count, 1)
        self.assertEqual(self.path.read_bytes(), original)

    def test_first_holding_can_be_saved_when_portfolio_is_missing(self):
        portfolio.add_holding("stocks", "TEST", 2, 10)
        recorded = portfolio.load_portfolio()
        self.assertEqual(recorded["stocks"]["TEST"]["invested"], 20)
        self.assertEqual(len(recorded["transactions"]), 1)
