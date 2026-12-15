"""Tests for CLI subcommands, config loading, and output reporters."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from agentlint.cli import main


class TestCliAndReporters(unittest.TestCase):
    def test_init_and_check_clean_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "tests").mkdir()

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_init = main(["init", str(root), "--with-config"])
            self.assertEqual(rc_init, 0)
            self.assertTrue((root / "AGENTS.md").is_file())
            self.assertTrue((root / ".agentlint.toml").is_file())

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_check = main(["check", str(root), "--no-color"])
            self.assertEqual(rc_check, 0)
            self.assertIn("PASS", buf.getvalue())

    def test_sarif_and_json_and_markdown_and_github_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Bad\nHidden\u202echar\n", encoding="utf-8"
            )

            # SARIF
            sarif_out = root / "report.sarif"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(
                    ["check", str(root), "--format", "sarif", "--output", str(sarif_out)]
                )
            self.assertEqual(rc, 1)
            sarif_data = json.loads(sarif_out.read_text(encoding="utf-8"))
            self.assertEqual(sarif_data["version"], "2.1.0")
            self.assertEqual(sarif_data["runs"][0]["results"][0]["ruleId"], "SEC001")

            # JSON
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_json = main(["check", str(root), "--format", "json", "--fail-on", "never"])
            self.assertEqual(rc_json, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["summary"]["error"], 1)

            # Markdown
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(["check", str(root), "--format", "markdown", "--fail-on", "never"])
            self.assertIn("| **ERROR** | `SEC001` |", buf.getvalue())

            # GitHub Actions annotations
            buf = io.StringIO()
            with redirect_stdout(buf):
                main(["check", str(root), "--format", "github", "--fail-on", "never"])
            self.assertIn("::error file=AGENTS.md", buf.getvalue())

    def test_rules_and_stats_commands(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc_rules = main(["rules"])
        self.assertEqual(rc_rules, 0)
        self.assertIn("SEC001", buf.getvalue())
        self.assertIn("MCP003", buf.getvalue())

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text("# Project\nSome real instructions here for testing stats.\n", encoding="utf-8")
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_stats = main(["stats", str(root)])
            self.assertEqual(rc_stats, 0)
            self.assertIn("AGENTS.md", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
