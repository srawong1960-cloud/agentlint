"""Tests for VIB001-VIB003 vibe-coding hygiene rules and Vibe Readiness Doctor."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agentlint.engine import scan_path


class TestVibeRules(unittest.TestCase):
    def test_vib001_unignored_env_and_safe_templates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("API_KEY=secret\n", encoding="utf-8")
            (root / ".env.local").write_text("DB_URL=postgres\n", encoding="utf-8")
            (root / ".env.example").write_text("API_KEY=changeme\n", encoding="utf-8")
            (root / "certs").mkdir()
            (root / "certs" / "prod.pem").write_text("cert\n", encoding="utf-8")

            res = scan_path(root)
            vib001 = [f for f in res.findings if f.rule_id == "VIB001"]
            flagged = {f.file for f in vib001}
            self.assertEqual(flagged, {".env", ".env.local", "certs/prod.pem"})

            # Add .gitignore with negation for .env.example
            (root / ".gitignore").write_text(
                ".env\n.env.*\n!.env.example\n*.pem\n", encoding="utf-8"
            )
            res_after = scan_path(root)
            vib001_after = [f for f in res_after.findings if f.rule_id == "VIB001"]
            self.assertEqual(vib001_after, [])

    def test_vib002_missing_ai_ignore_shields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("SECRET=123\n", encoding="utf-8")
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")

            res = scan_path(root)
            vib002 = [f for f in res.findings if f.rule_id == "VIB002"]
            self.assertEqual(len(vib002), 1)

            (root / ".cursorignore").write_text(".env*\n", encoding="utf-8")
            res_after = scan_path(root)
            vib002_after = [f for f in res_after.findings if f.rule_id == "VIB002"]
            self.assertEqual(vib002_after, [])

    def test_vib003_package_script_drift_and_malformed_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps({"scripts": {"dev": "next dev", "test": "vitest"}}),
                encoding="utf-8",
            )
            (root / "AGENTS.md").write_text(
                "# Project\n"
                "Install via `npm install`.\n"
                "Run `npm run test` before pushing.\n"
                "Run `pnpm run typecheck` and `yarn deploy` in CI.\n",
                encoding="utf-8",
            )

            res = scan_path(root)
            vib003 = [f for f in res.findings if f.rule_id == "VIB003"]
            msgs = " ".join(f.message for f in vib003)
            self.assertEqual(len(vib003), 2)
            self.assertIn("typecheck", msgs)
            self.assertIn("deploy", msgs)
            self.assertNotIn("test", msgs)
            self.assertNotIn("install", msgs)

            # Malformed package.json should not crash
            (root / "package.json").write_text("{broken json", encoding="utf-8")
            res_broken = scan_path(root)
            self.assertEqual([f for f in res_broken.findings if f.rule_id == "VIB003"], [])


class TestVibeDoctor(unittest.TestCase):
    def test_doctor_clean_repo_with_git_hook_scores_100_grade_a(self) -> None:
        from agentlint.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Project\nClean repository instructions with enough words for hygiene.\n",
                encoding="utf-8",
            )
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            hooks_dir = root / ".git" / "hooks"
            hooks_dir.mkdir(parents=True)
            (hooks_dir / "pre-commit").write_text(
                "#!/bin/sh\nagentlint check . --fail-on error\n", encoding="utf-8"
            )

            report = run_doctor(root)
            self.assertEqual(report.score, 100)
            self.assertEqual(report.grade, "A")
            self.assertEqual(len(report.pillars), 4)
            self.assertEqual(sum(p.max_score for p in report.pillars), 100)

    def test_doctor_non_git_empty_repo_recommends_init(self) -> None:
        from agentlint.doctor import run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = run_doctor(root)
            self.assertEqual(report.pillars[1].score, 10)  # 25 - 15 missing root instructions
            self.assertEqual(report.pillars[3].score, 10)  # non-git baseline
            self.assertTrue(
                any("agentlint init --smart" in rec for rec in report.recommendations)
            )

    def test_doctor_vulnerable_repo_clamps_pillars_grade_f(self) -> None:
        from agentlint.doctor import run_doctor

        vuln = Path(__file__).resolve().parent.parent / "examples" / "vulnerable_repo"
        report = run_doctor(vuln)
        self.assertEqual(report.grade, "F")
        self.assertLess(report.score, 60)
        for p in report.pillars:
            self.assertGreaterEqual(p.score, 0)
            self.assertLessEqual(p.score, p.max_score)

    def test_doctor_formats_json_markdown_badge_and_ascii_fallback(self) -> None:
        from agentlint.doctor import format_badge, format_doctor_report, run_doctor

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Project\nClean instructions with sufficient words for testing formats.\n",
                encoding="utf-8",
            )
            report = run_doctor(root)

            json_out = format_doctor_report(report, fmt="json")
            data = json.loads(json_out)
            self.assertEqual(data["score"], report.score)
            self.assertEqual(data["grade"], report.grade)
            self.assertEqual(len(data["pillars"]), 4)

            md_out = format_doctor_report(report, fmt="markdown")
            self.assertIn("| Pillar | Score |", md_out)

            badge = format_badge(report)
            self.assertTrue(badge.startswith("![Vibe Score](https://img.shields.io/badge/vibe%20score-"))

            ascii_out = format_doctor_report(
                report, fmt="terminal", use_color=False, ascii_only=True
            )
            ascii_out.encode("ascii")  # Must not raise UnicodeEncodeError


if __name__ == "__main__":
    unittest.main()
