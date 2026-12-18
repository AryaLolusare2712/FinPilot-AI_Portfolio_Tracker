import unittest

from core.quote_display import format_quote_change


class QuoteChangeTests(unittest.TestCase):
    def test_failed_quote_shows_unavailable(self):
        for holding in ({"data_error": True}, {"data_error": True, "change_pct": 0}):
            with self.subTest(holding=holding):
                self.assertEqual(format_quote_change(holding), "Unavailable")

    def test_successful_quote_keeps_its_signed_percentage(self):
        for change, expected in ((1.25, "+1.25%"), (-2.5, "-2.50%"), (0, "+0.00%")):
            with self.subTest(change=change):
                holding = {"data_error": False, "change_pct": change}
                self.assertEqual(format_quote_change(holding), expected)
