"""Tests for v0.4.0 features: incremental baselines, frontmatter auto-fix, typed API, and monorepos."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import agentlint
from agentlint import (
    RULES,
    Finding,
    ScanResult,
    Severity,
    filter_with_baseline,
    fix_path,
    load_baseline,
    run_doctor,
    scan_path,
    write_baseline,
)
from agentlint.baseline import finding_fingerprint
from agentlint.cli import main


class TestBaselineMode(unittest.TestCase):
    def test_write_load_and_line_shift_stability(self) -> None:
        f1 = Finding(
            rule_id="SEC001",
            severity=Severity.ERROR,
            file="AGENTS.md",
            line=3,
            message="Dangerous invisible character detected.",
        )
        f1_shifted = Finding(
            rule_id="SEC001",
            severity=Severity.ERROR,
            file="AGENTS.md",
            line=18,
            message="Dangerous invisible character detected.",
        )
        f2 = Finding(
            rule_id="SEC004",
            severity=Severity.WARNING,
            file="CLAUDE.md",
            line=5,
            message="Suspicious directive phrase.",
        )

        self.assertEqual(finding_fingerprint(f1), finding_fingerprint(f1_shifted))
        self.assertNotEqual(finding_fingerprint(f1), finding_fingerprint(f2))

        with tempfile.TemporaryDirectory() as tmp:
            baseline_file = Path(tmp) / ".agentlint-baseline.json"
            initial = ScanResult(root=Path(tmp), findings=[f1])
            count = write_baseline(initial, baseline_file)
            self.assertEqual(count, 1)

            fps = load_baseline(baseline_file)
            self.assertEqual(len(fps), 1)

            rerun = ScanResult(root=Path(tmp), findings=[f1_shifted, f2])
            filtered, suppressed = filter_with_baseline(rerun, fps)
            self.assertEqual(suppressed, 1)
            self.assertEqual([f.rule_id for f in filtered.findings], ["SEC004"])

    def test_cli_write_baseline_and_incremental_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Trigger TOK003 (warning) + SEC004 (warning) + SEC005 (error/warning: curl pipe is warning)
            # Trigger SKL001 (error) initially
            skill_dir = root / "skills" / "deploy-helper"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "# Deploy Helper\nRun verified staging and production deployment scripts safely with rollback notes.\n",
                encoding="utf-8",
            )

            baseline_path = root / ".agentlint-baseline.json"

            out_write = io.StringIO()
            with redirect_stdout(out_write):
                rc_write = main(
                    ["check", str(root), "--write-baseline", str(baseline_path)]
                )
            self.assertEqual(rc_write, 0)
            self.assertTrue(baseline_path.is_file())
            self.assertIn("Wrote 1 baseline finding(s)", out_write.getvalue())

            # Re-running with --baseline suppresses legacy SKL001 -> exit 0 even with --fail-on error
            out_clean = io.StringIO()
            err_clean = io.StringIO()
            with redirect_stdout(out_clean), redirect_stderr(err_clean):
                rc_clean = main(
                    [
                        "check",
                        str(root),
                        "--baseline",
                        str(baseline_path),
                        "--fail-on",
                        "error",
                        "--no-color",
                    ]
                )
            self.assertEqual(rc_clean, 0)
            self.assertIn("Baseline suppressed 1 existing finding(s).", err_clean.getvalue())

            # Introduce a new ERROR finding -> --baseline fails CI with exit code 1
            codex_dir = root / ".codex"
            codex_dir.mkdir()
            (codex_dir / "config.toml").write_text(
                'sandbox_mode = "danger-full-access"\n', encoding="utf-8"
            )
            out_new = io.StringIO()
            err_new = io.StringIO()
            with redirect_stdout(out_new), redirect_stderr(err_new):
                rc_new = main(
                    [
                        "check",
                        str(root),
                        "--baseline",
                        str(baseline_path),
                        "--fail-on",
                        "error",
                        "--no-color",
                    ]
                )
            self.assertEqual(rc_new, 1)
            self.assertIn("PRM001", out_new.getvalue())

    def test_cli_baseline_error_handling(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# AGENTS\nClean instructions with plenty of project context words here.\n",
                encoding="utf-8",
            )
            missing = root / "missing-baseline.json"
            err_missing = io.StringIO()
            with redirect_stderr(err_missing):
                rc_missing = main(["check", str(root), "--baseline", str(missing)])
            self.assertEqual(rc_missing, 2)
            self.assertIn("Baseline file not found", err_missing.getvalue())

            bad = root / "bad-baseline.json"
            bad.write_text("{not valid json", encoding="utf-8")
            err_bad = io.StringIO()
            with redirect_stderr(err_bad):
                rc_bad = main(["check", str(root), "--baseline", str(bad)])
            self.assertEqual(rc_bad, 2)
            self.assertIn("Invalid baseline JSON", err_bad.getvalue())

            wrong_ver = root / "v99-baseline.json"
            wrong_ver.write_text(json.dumps({"version": 99, "entries": []}), encoding="utf-8")
            err_ver = io.StringIO()
            with redirect_stderr(err_ver):
                rc_ver = main(["check", str(root), "--baseline", str(wrong_ver)])
            self.assertEqual(rc_ver, 2)
            self.assertIn("Unsupported baseline schema", err_ver.getvalue())

    def test_baseline_default_path_and_json_stdout_cleanliness(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "deploy-helper"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "# Deploy Helper\nRun verified staging and production deployment scripts safely with rollback notes.\n",
                encoding="utf-8",
            )
            default_bp = root / ".agentlint-baseline.json"
            old_cwd = Path.cwd()
            try:
                import os

                os.chdir(root)
                out_w = io.StringIO()
                with redirect_stdout(out_w):
                    rc_w = main(["check", ".", "--write-baseline"])
                self.assertEqual(rc_w, 0)
                self.assertTrue(default_bp.is_file())

                out_j = io.StringIO()
                err_j = io.StringIO()
                with redirect_stdout(out_j), redirect_stderr(err_j):
                    rc_j = main(["check", ".", "--baseline", "--format", "json"])
                self.assertEqual(rc_j, 0)
                parsed = json.loads(out_j.getvalue())
                self.assertEqual(parsed["findings"], [])
                self.assertEqual(parsed["summary"]["error"], 0)
                self.assertEqual(err_j.getvalue(), "")
            finally:
                os.chdir(old_cwd)

    def test_write_baseline_deduplicates_identical_fingerprints(self) -> None:
        f = Finding(
            rule_id="SEC004",
            severity=Severity.WARNING,
            file="AGENTS.md",
            line=1,
            message="Duplicate phrase.",
        )
        f_dup = Finding(
            rule_id="SEC004",
            severity=Severity.WARNING,
            file="AGENTS.md",
            line=9,
            message="Duplicate phrase.",
        )
        with tempfile.TemporaryDirectory() as tmp:
            bp = Path(tmp) / "sub" / ".agentlint-baseline.json"
            count = write_baseline(ScanResult(root=Path(tmp), findings=[f, f_dup]), bp)
            self.assertEqual(count, 1)

    def test_sanitize_skill_name_fallback_in_fix_frontmatter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            weird_dir = root / "skills" / "___" / "SKILL.md"
            weird_dir.parent.mkdir(parents=True)
            weird_dir.write_text("# Helper\nFallback skill name test.\n", encoding="utf-8")
            fix_path(weird_dir, fix_frontmatter=True)
            content = weird_dir.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("---\nname: custom-skill\n"))


class TestFrontmatterAndAllAutoFix(unittest.TestCase):
    def test_fix_frontmatter_skill_and_cursor_dry_run_and_apply(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_file = root / "skills" / "Code_Reviewer!" / "SKILL.md"
            skill_file.parent.mkdir(parents=True)
            original_skill = "# Code Reviewer\nReview PRs carefully.\n"
            skill_file.write_text(original_skill, encoding="utf-8")

            rule_file = root / ".cursor" / "rules" / "Python Style.mdc"
            rule_file.parent.mkdir(parents=True)
            original_rule = "Always add type hints to public functions.\n"
            rule_file.write_text(original_rule, encoding="utf-8")

            dry = fix_path(root, dry_run=True, fix_frontmatter=True)
            self.assertEqual(dry.total_frontmatter_added, 2)
            self.assertEqual(skill_file.read_text(encoding="utf-8"), original_skill)
            self.assertEqual(rule_file.read_text(encoding="utf-8"), original_rule)

            applied = fix_path(root, dry_run=False, fix_frontmatter=True)
            self.assertEqual(applied.total_frontmatter_added, 2)

            # SKILL.md should now pass SKL001/SKL002 and use sanitized kebab-case `code-reviewer`
            new_skill = skill_file.read_text(encoding="utf-8")
            self.assertTrue(new_skill.startswith("---\nname: code-reviewer\n"))
            post_scan = scan_path(root)
            rule_ids = {f.rule_id for f in post_scan.findings}
            self.assertNotIn("SKL001", rule_ids)
            self.assertNotIn("SKL002", rule_ids)
            self.assertNotIn("CUR001", rule_ids)

            # Exact directory match folder passes SKL003 too
            clean_skill = root / "skills" / "deploy-helper" / "SKILL.md"
            clean_skill.parent.mkdir(parents=True)
            clean_skill.write_text("# Deploy Helper\nDeploy steps.\n", encoding="utf-8")
            fix_path(clean_skill, fix_frontmatter=True)
            clean_scan = scan_path(clean_skill)
            self.assertFalse(
                any(f.rule_id in {"SKL001", "SKL002", "SKL003"} for f in clean_scan.findings)
            )

    def test_cli_fix_all_combines_unicode_frontmatter_and_shields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_file = root / "skills" / "lint-helper" / "SKILL.md"
            skill_file.parent.mkdir(parents=True)
            # Include invisible U+200B + missing YAML frontmatter
            skill_file.write_text("# Lint\u200b Helper\nRun checks safely.\n", encoding="utf-8")

            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(["fix", str(root), "--all"])
            self.assertEqual(rc, 0)
            stdout_text = out.getvalue()
            self.assertIn("Stripped 1 hidden Unicode", stdout_text)
            self.assertIn("Added skill YAML frontmatter stub", stdout_text)
            self.assertIn("Added", stdout_text)
            self.assertTrue((root / ".gitignore").is_file())
            self.assertTrue((root / ".cursorignore").is_file())
            self.assertTrue((root / ".claudeignore").is_file())
            fixed_text = skill_file.read_text(encoding="utf-8")
            self.assertNotIn("\u200b", fixed_text)
            self.assertTrue(fixed_text.startswith("---\nname: lint-helper\n"))


class TestPublicAPIAndMonorepo(unittest.TestCase):
    def test_public_typed_api_exports(self) -> None:
        self.assertEqual(agentlint.__version__, "0.4.0")
        self.assertEqual(len(RULES), 31)
        pkg_dir = Path(agentlint.__file__).resolve().parent
        self.assertTrue((pkg_dir / "py.typed").is_file())

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# AGENTS\nUse python -m unittest to verify every pull request carefully.\n",
                encoding="utf-8",
            )
            res = scan_path(root)
            self.assertGreaterEqual(len(res.files), 1)
            doc = run_doctor(root)
            self.assertGreaterEqual(doc.score, 60)

    def test_nested_monorepo_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "AGENTS.md").write_text(
                "# Root AGENTS\nShared instructions for the whole monorepo workspace.\n",
                encoding="utf-8",
            )
            sub_a = root / "packages" / "web"
            sub_a.mkdir(parents=True)
            (sub_a / "AGENTS.md").write_text(
                "# Web Package\nRun npm test inside packages/web before opening a PR.\n",
                encoding="utf-8",
            )
            sub_b = root / "services" / "api" / "skills" / "db-migrate"
            sub_b.mkdir(parents=True)
            (sub_b / "SKILL.md").write_text(
                "---\nname: db-migrate\ndescription: Run database migrations safely.\n---\n\n# Migrate\nUse alembic upgrade head.\n",
                encoding="utf-8",
            )

            res = scan_path(root)
            discovered = {df.rel_path for df in res.files}
            self.assertEqual(
                discovered,
                {
                    "AGENTS.md",
                    "packages/web/AGENTS.md",
                    "services/api/skills/db-migrate/SKILL.md",
                },
            )
