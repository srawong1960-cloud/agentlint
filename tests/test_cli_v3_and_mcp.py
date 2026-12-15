"""End-to-end tests for v0.3.0 CLI commands (doctor, shield, init --smart, fix --shield-env) and MCP tools."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from agentlint.cli import main
from agentlint.mcp_server import run_stdio_server


class TestCliV3Commands(unittest.TestCase):
    def test_cli_doctor_formats_badge_and_fail_under(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Empty directory: non-git (10/15) + missing AGENTS.md (10/25) -> 80/100 (B)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_fail = main(
                    ["doctor", str(root), "--format", "json", "--fail-under", "90"]
                )
            self.assertEqual(rc_fail, 1)
            data = json.loads(buf.getvalue())
            self.assertEqual(data["score"], 80)
            self.assertEqual(data["grade"], "B")

            buf_pass = io.StringIO()
            with redirect_stdout(buf_pass):
                rc_pass = main(
                    ["doctor", str(root), "--format", "markdown", "--fail-under", "80"]
                )
            self.assertEqual(rc_pass, 0)
            self.assertIn("80/100 (Grade B)", buf_pass.getvalue())

            buf_badge = io.StringIO()
            with redirect_stdout(buf_badge):
                rc_badge = main(["doctor", str(root), "--badge"])
            self.assertEqual(rc_badge, 0)
            self.assertIn("![Vibe Score](https://img.shields.io/badge/vibe%20score-80%2F100%20(B)-green)", buf_badge.getvalue())

    def test_cli_init_smart_and_shield_commands(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git" / "hooks").mkdir(parents=True)
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {"dev": "next dev", "test": "vitest run"},
                        "dependencies": {"next": "15.0.0"},
                    }
                ),
                encoding="utf-8",
            )
            (root / "pnpm-lock.yaml").write_text("", encoding="utf-8")
            (root / "app").mkdir()

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc_init = main(["init", str(root), "--smart"])
            self.assertEqual(rc_init, 0)
            self.assertTrue((root / "AGENTS.md").is_file())
            self.assertTrue((root / ".cursorignore").is_file())
            self.assertTrue((root / ".claudeignore").is_file())
            self.assertTrue((root / ".gitignore").is_file())

            buf_sh = io.StringIO()
            with redirect_stdout(buf_sh):
                rc_install = main(["shield", "install", str(root)])
            self.assertEqual(rc_install, 0)

            buf_st = io.StringIO()
            with redirect_stdout(buf_st):
                rc_status = main(["shield", "status", str(root)])
            self.assertEqual(rc_status, 0)
            self.assertIn("installed", buf_st.getvalue())

            buf_doc = io.StringIO()
            with redirect_stdout(buf_doc):
                rc_doc = main(
                    ["doctor", str(root), "--format", "json", "--fail-under", "100"]
                )
            self.assertEqual(rc_doc, 0)
            doc_data = json.loads(buf_doc.getvalue())
            self.assertEqual(doc_data["score"], 100)
            self.assertEqual(doc_data["grade"], "A")

            buf_un = io.StringIO()
            with redirect_stdout(buf_un):
                rc_un = main(["shield", "uninstall", str(root)])
            self.assertEqual(rc_un, 0)
            self.assertFalse((root / ".git" / "hooks" / "pre-commit").exists())

    def test_cli_fix_shield_env_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("SECRET=demo\n", encoding="utf-8")
            (root / "AGENTS.md").write_text(
                "# Project\nText with enough words and hidden\u200bchar.\n",
                encoding="utf-8",
            )

            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["fix", str(root), "--shield-env"])
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("Stripped 1 hidden Unicode", out)
            self.assertIn(".gitignore", out)
            self.assertIn(".cursorignore", out)


class TestMcpV3Tools(unittest.TestCase):
    def test_mcp_server_doctor_and_init_preview_tools(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps({"scripts": {"test": "vitest"}, "dependencies": {"react": "19.0.0"}}),
                encoding="utf-8",
            )
            (root / "src").mkdir()

            requests = [
                {"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "agentlint_doctor", "arguments": {"path": str(root)}},
                },
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "agentlint_init_preview", "arguments": {"path": str(root)}},
                },
            ]

            stdin = io.StringIO("\n".join(json.dumps(r) for r in requests) + "\n")
            stdout = io.StringIO()
            rc = run_stdio_server(stdin=stdin, stdout=stdout)
            self.assertEqual(rc, 0)

            responses = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
            self.assertEqual(len(responses), 3)

            tool_names = [t["name"] for t in responses[0]["result"]["tools"]]
            self.assertEqual(
                tool_names,
                [
                    "agentlint_check",
                    "agentlint_stats",
                    "agentlint_explain_rule",
                    "agentlint_doctor",
                    "agentlint_init_preview",
                ],
            )

            doc_payload = json.loads(responses[1]["result"]["content"][0]["text"])
            self.assertIn("score", doc_payload)
            self.assertIn("pillars", doc_payload)

            init_payload = json.loads(responses[2]["result"]["content"][0]["text"])
            self.assertIn("React", init_payload["stack"]["frameworks"])
            self.assertIn("npm run test", init_payload["agents_md"])
            self.assertFalse((root / "AGENTS.md").exists())


if __name__ == "__main__":
    unittest.main()
