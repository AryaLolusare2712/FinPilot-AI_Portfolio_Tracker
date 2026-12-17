import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]


class PortfolioPathTests(unittest.TestCase):
    def run_in(self, working_dir, configured_path, command):
        env = {**os.environ, "PYTHONPATH": str(PROJECT)}
        env.pop("FINPILOT_PORTFOLIO_FILE", None)
        if configured_path is not None:
            env["FINPILOT_PORTFOLIO_FILE"] = configured_path
        return subprocess.run(
            [sys.executable, "-c", "from core import portfolio; " + command],
            cwd=working_dir, env=env, capture_output=True, text=True,
        )

    def test_configured_legacy_file_is_used_from_another_directory(self):
        with tempfile.TemporaryDirectory() as root:
            first = Path(root) / "old-launch"
            second = Path(root) / "new-launch"
            first.mkdir()
            second.mkdir()
            original = first / "portfolio.json"
            original.write_text('{"stocks":{"TEST":{"quantity":2,"buy_price":4}}}')
            result = self.run_in(
                second, str(original),
                'print(portfolio.load_portfolio()["stocks"]["TEST"]["quantity"])',
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "2")
            self.assertFalse((second / "portfolio.json").exists())
            followup = self.run_in(first, str(original), "print(portfolio.PORTFOLIO_FILE)")
            self.assertEqual(followup.stdout.strip(), str(original))

    def test_default_retains_the_launch_path(self):
        with tempfile.TemporaryDirectory() as root:
            result = self.run_in(root, None, "print(portfolio.PORTFOLIO_FILE)")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(Path(result.stdout.strip()), Path(root) / "portfolio.json")

    def test_relative_override_is_rejected(self):
        with tempfile.TemporaryDirectory() as root:
            result = self.run_in(root, "relative.json", "print(portfolio.PORTFOLIO_FILE)")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("absolute path", result.stderr)
