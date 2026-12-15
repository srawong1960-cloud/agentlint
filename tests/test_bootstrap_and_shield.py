"""Tests for stack-aware smart bootstrapper, fix --shield-env, and local Git shield."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agentlint.engine import scan_path


class TestSmartBootstrapAndFixShield(unittest.TestCase):
    def test_detect_node_nextjs_pnpm_stack_and_render_agents_md(self) -> None:
        from agentlint.bootstrap import detect_stack, render_smart_agents_md

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text(
                json.dumps(
                    {
                        "name": "vibe-app",
                        "scripts": {
                            "dev": "next dev",
                            "build": "next build",
                            "test": "vitest run",
                            "lint": "eslint .",
                        },
                        "dependencies": {
                            "next": "15.0.0",
                            "react": "19.0.0",
                            "@supabase/supabase-js": "2.0.0",
                        },
                        "devDependencies": {
                            "typescript": "5.6.0",
                            "tailwindcss": "4.0.0",
                            "vitest": "2.0.0",
                        },
                    }
                ),
                encoding="utf-8",
            )
            (root / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
            (root / "tsconfig.json").write_text("{}\n", encoding="utf-8")
            (root / "app").mkdir()
            (root / "components").mkdir()

            profile = detect_stack(root)
            self.assertIn("TypeScript", profile.languages)
            self.assertIn("Next.js", profile.frameworks)
            self.assertIn("Tailwind CSS", profile.frameworks)
            self.assertIn("Supabase", profile.frameworks)
            self.assertIn("Vitest", profile.frameworks)
            self.assertEqual(profile.package_manager, "pnpm")
            self.assertEqual(profile.commands.get("test"), "pnpm run test")
            self.assertIn("app/", profile.directories)

            rendered = render_smart_agents_md(root, profile)
            self.assertIn("pnpm run test", rendered)
            self.assertIn("app/", rendered)
            (root / "AGENTS.md").write_text(rendered, encoding="utf-8")
            res = scan_path(root)
            self.assertEqual(res.findings, [])

    def test_detect_python_uv_fastapi_and_go_rust_and_malformed_json(self) -> None:
        from agentlint.bootstrap import detect_stack

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "package.json").write_text("{bad json", encoding="utf-8")
            (root / "pyproject.toml").write_text(
                '[project]\ndependencies = ["fastapi>=0.115", "pytest>=8.0"]\n',
                encoding="utf-8",
            )
            (root / "uv.lock").write_text("", encoding="utf-8")
            (root / "go.mod").write_text("module example.com/app\n", encoding="utf-8")
            (root / "Cargo.toml").write_text('[package]\nname = "demo"\n', encoding="utf-8")

            profile = detect_stack(root)
            self.assertIn("Python", profile.languages)
            self.assertIn("Go", profile.languages)
            self.assertIn("Rust", profile.languages)
            self.assertIn("FastAPI", profile.frameworks)
            self.assertIn("uv run pytest", profile.commands.values())

    def test_ensure_ignore_shields_is_idempotent_and_preserves_user_lines(self) -> None:
        from agentlint.bootstrap import ensure_ignore_shields

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".gitignore").write_text("# custom rules\nbuild/\n", encoding="utf-8")

            first = ensure_ignore_shields(root)
            added_map = dict(first)
            self.assertGreater(added_map[".gitignore"], 0)
            self.assertGreater(added_map[".cursorignore"], 0)
            self.assertGreater(added_map[".claudeignore"], 0)

            gitignore_text = (root / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("# custom rules", gitignore_text)
            self.assertIn("build/", gitignore_text)
            self.assertIn(".env.*", gitignore_text)
            self.assertIn("!.env.example", gitignore_text)

            second = ensure_ignore_shields(root)
            self.assertTrue(all(count == 0 for _, count in second))

    def test_fix_path_with_shield_env_clears_sec001_vib001_vib002(self) -> None:
        from agentlint.fixer import fix_path

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".env").write_text("TOKEN=secret\n", encoding="utf-8")
            (root / "AGENTS.md").write_text(
                "# Project\nInstructions with enough words and hidden\u200bchar.\n",
                encoding="utf-8",
            )

            summary = fix_path(root, shield_env=True)
            self.assertEqual(summary.total_removed_chars, 1)
            self.assertTrue(any(count > 0 for _, count in summary.shielded_files))

            res = scan_path(root)
            ids = {f.rule_id for f in res.findings}
            self.assertNotIn("SEC001", ids)
            self.assertNotIn("VIB001", ids)
            self.assertNotIn("VIB002", ids)


class TestGitShield(unittest.TestCase):
    def test_shield_install_status_and_uninstall_lifecycle(self) -> None:
        from agentlint.shield import SHIELD_MARKER, install_shield, shield_status, uninstall_shield

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git" / "hooks").mkdir(parents=True)

            st0 = shield_status(root)
            self.assertTrue(st0.is_git_repo)
            self.assertEqual(st0.state, "not_installed")

            st1 = install_shield(root)
            self.assertEqual(st1.state, "installed")
            hook_path = root / ".git" / "hooks" / "pre-commit"
            self.assertTrue(hook_path.is_file())
            raw_bytes = hook_path.read_bytes()
            self.assertNotIn(b"\r\n", raw_bytes)
            hook_text = raw_bytes.decode("utf-8")
            self.assertIn(SHIELD_MARKER, hook_text)
            self.assertIn("agentlint check . --fail-on error", hook_text)

            st2 = uninstall_shield(root)
            self.assertEqual(st2.state, "not_installed")
            self.assertFalse(hook_path.exists())

    def test_shield_refuses_non_git_and_protects_custom_hook(self) -> None:
        from agentlint.shield import install_shield, shield_status, uninstall_shield

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(shield_status(root).state, "not_a_git_repo")
            with self.assertRaises(FileNotFoundError):
                install_shield(root)

            hooks_dir = root / ".git" / "hooks"
            hooks_dir.mkdir(parents=True)
            hook_path = hooks_dir / "pre-commit"
            hook_path.write_text("#!/bin/sh\necho custom hook\n", encoding="utf-8")

            self.assertEqual(shield_status(root).state, "custom_hook")
            with self.assertRaises(FileExistsError):
                install_shield(root, force=False)
            with self.assertRaises(PermissionError):
                uninstall_shield(root)

            st_forced = install_shield(root, force=True)
            self.assertEqual(st_forced.state, "installed")


if __name__ == "__main__":
    unittest.main()
