"""Command-line interface for agentlint."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agentlint import __version__
from agentlint.config import load_config
from agentlint.engine import scan_path
from agentlint.fixer import SYNC_TARGETS, fix_path, sync_wrappers
from agentlint.mcp_server import run_stdio_server
from agentlint.reporters import format_report
from agentlint.rules import RULES

_AGENTS_MD_TEMPLATE = """# AGENTS.md

## Project Overview

Briefly describe what this repository does and its core architecture.

## Build & Test Commands

- Install dependencies: `...`
- Run tests: `...`
- Lint / format: `...`

## Repository Structure

- `src/`: Application source code
- `tests/`: Automated test suite

## Coding Conventions

- Keep changes focused and include tests for new behavior.
- Never commit API keys, tokens, or secrets into code or agent configs.
"""

_CONFIG_TOML_TEMPLATE = """# agentlint configuration
max_file_tokens_warn = 2500
max_file_tokens_error = 6000
max_total_tokens_warn = 8000
max_always_apply_rule_tokens = 800
disable = []
ignore_paths = []
"""


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agentlint",
        description=(
            "Zero-dependency linter, security auditor, and token-budget checker "
            "for AI coding agent configs (AGENTS.md, CLAUDE.md, SKILL.md, Cursor, Codex, MCP)."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )

    sub = parser.add_subparsers(dest="command", required=True)

    # check
    p_check = sub.add_parser(
        "check",
        help="Scan a repository or file for security, permission, skill, token, reference, and MCP issues.",
    )
    p_check.add_argument(
        "path", nargs="?", default=".", help="File or directory to scan (default: .)"
    )
    p_check.add_argument(
        "--format",
        choices=["terminal", "json", "sarif", "markdown", "github"],
        default="terminal",
        help="Output format (default: terminal)",
    )
    p_check.add_argument(
        "--fail-on",
        choices=["error", "warning", "info", "never"],
        default="error",
        help="Minimum severity level that exits with code 1 (default: error)",
    )
    p_check.add_argument(
        "--select",
        default=None,
        help="Comma-separated rule IDs to run exclusively (e.g., SEC001,PRM001,MCP002)",
    )
    p_check.add_argument(
        "--ignore",
        default=None,
        help="Comma-separated rule IDs to suppress (e.g., DRF001,TOK003)",
    )
    p_check.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to a custom .agentlint.toml configuration file",
    )
    p_check.add_argument(
        "--output",
        "-o",
        type=Path,
        default=None,
        help="Write formatted report to a file in addition to stdout",
    )
    p_check.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colors in terminal output",
    )

    # fix
    p_fix = sub.add_parser(
        "fix",
        help="Safely strip dangerous invisible/bidirectional/Tag Unicode characters (SEC001).",
    )
    p_fix.add_argument(
        "path", nargs="?", default=".", help="File or directory to clean (default: .)"
    )
    p_fix.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without modifying files on disk",
    )
    p_fix.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to a custom .agentlint.toml configuration file",
    )

    # sync
    p_sync = sub.add_parser(
        "sync",
        help="Generate lightweight wrapper files (CLAUDE.md, GEMINI.md, .cursorrules, Copilot) pointing to AGENTS.md.",
    )
    p_sync.add_argument(
        "path", nargs="?", default=".", help="Repository root containing AGENTS.md (default: .)"
    )
    p_sync.add_argument(
        "--targets",
        default="claude,gemini,cursor",
        help=f"Comma-separated targets from: {', '.join(sorted(SYNC_TARGETS))} (default: claude,gemini,cursor)",
    )
    p_sync.add_argument(
        "--dry-run",
        action="store_true",
        help="Show which wrapper files would be created/updated without writing",
    )
    p_sync.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing wrapper files",
    )

    # stats
    p_stats = sub.add_parser(
        "stats", help="Show token budget and size breakdown for all discovered agent files."
    )
    p_stats.add_argument(
        "path", nargs="?", default=".", help="Directory or file to analyze (default: .)"
    )

    # rules
    p_rules = sub.add_parser(
        "rules", help="List all built-in rules, or inspect one rule in detail."
    )
    p_rules.add_argument(
        "rule_id",
        nargs="?",
        default=None,
        help="Optional rule ID (e.g., SEC001, PRM001) to show detailed explanation",
    )

    # init
    p_init = sub.add_parser(
        "init", help="Scaffold a clean AGENTS.md and optional .agentlint.toml."
    )
    p_init.add_argument(
        "path", nargs="?", default=".", help="Target directory (default: .)"
    )
    p_init.add_argument(
        "--with-config",
        action="store_true",
        help="Also create a .agentlint.toml configuration file",
    )
    p_init.add_argument(
        "--force",
        action="store_true",
        help="Overwrite existing files if they already exist",
    )

    # mcp
    sub.add_parser(
        "mcp",
        help="Start a zero-dependency MCP stdio server so Codex/Claude/Cursor can call agentlint.",
    )

    return parser


def _parse_rule_csv(raw: str | None) -> set[str]:
    if not raw:
        return set()
    return {tok.strip().upper() for tok in raw.split(",") if tok.strip()}


def _cmd_check(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.exists():
        print(f"agentlint: path not found: {target}", file=sys.stderr)
        return 2

    resolved = target.resolve()
    repo_root = resolved.parent if resolved.is_file() else resolved
    cfg = load_config(repo_root, explicit_path=args.config)

    selected = _parse_rule_csv(args.select)
    if selected:
        cfg.selected_rules = selected
    ignored = _parse_rule_csv(args.ignore)
    if ignored:
        cfg.disabled_rules |= ignored

    result = scan_path(target, config=cfg)
    use_color = (not args.no_color) and sys.stdout.isatty()
    report = format_report(result, fmt=args.format, use_color=use_color)

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(report + "\n", encoding="utf-8")

    print(report)
    return 1 if result.should_fail(args.fail_on) else 0


def _cmd_fix(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.exists():
        print(f"agentlint: path not found: {target}", file=sys.stderr)
        return 2

    summary = fix_path(target, dry_run=args.dry_run, config_path=args.config)
    if not summary.modified_files:
        print(f"Scanned {summary.scanned_files} file(s): no dangerous hidden Unicode characters found.")
        return 0

    verb = "Would strip" if summary.dry_run else "Stripped"
    for item in summary.modified_files:
        print(f"{verb} {item.removed_unicode_chars} hidden Unicode char(s) from {item.file}")
    print(
        f"Summary: {verb.lower()} {summary.total_removed_chars} char(s) across "
        f"{len(summary.modified_files)}/{summary.scanned_files} file(s)."
    )
    return 0


def _cmd_sync(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.exists():
        print(f"agentlint: path not found: {target}", file=sys.stderr)
        return 2

    targets = [t.strip() for t in args.targets.split(",") if t.strip()]
    try:
        actions = sync_wrappers(target, targets=targets, dry_run=args.dry_run, force=args.force)
    except (FileNotFoundError, ValueError) as exc:
        print(f"agentlint: {exc}", file=sys.stderr)
        return 2

    for act in actions:
        print(f"{act.status:<13} {act.rel_path}")
    return 0


def _cmd_stats(args: argparse.Namespace) -> int:
    target = Path(args.path)
    if not target.exists():
        print(f"agentlint: path not found: {target}", file=sys.stderr)
        return 2

    result = scan_path(target)
    if not result.stats:
        print("No AI agent files found.")
        return 0

    print(f"{'FILE':<42} {'FAMILY':<15} {'LINES':>6} {'WORDS':>7} {'~TOKENS':>9}")
    print("-" * 83)
    for s in result.stats:
        print(
            f"{s.file:<42} {s.agent_family:<15} {s.lines:>6} {s.words:>7} {s.estimated_tokens:>9,}"
        )
    print("-" * 83)
    print(f"{'TOTAL INSTRUCTION TOKENS':<72} {result.total_tokens:>9,}")
    return 0


def _cmd_rules(rule_id: str | None = None) -> int:
    if rule_id:
        rid = rule_id.strip().upper()
        rule = RULES.get(rid)
        if rule is None:
            print(f"agentlint: unknown rule `{rid}`", file=sys.stderr)
            return 2
        print(f"{rule.rule_id} ({rule.name})")
        print(f"Category: {rule.category}")
        print(f"Severity: {rule.default_severity.value}")
        print(f"Summary:  {rule.summary}")
        print("")
        print(rule.help_text)
        return 0

    print(f"{'RULE':<8} {'SEV':<8} {'CATEGORY':<12} SUMMARY")
    print("-" * 92)
    for rid, rule in sorted(RULES.items()):
        print(
            f"{rid:<8} {rule.default_severity.value:<8} {rule.category:<12} {rule.summary}"
        )
    return 0


def _cmd_init(args: argparse.Namespace) -> int:
    target_dir = Path(args.path).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    agents_md = target_dir / "AGENTS.md"
    if agents_md.exists() and not args.force:
        print(f"Skipped {agents_md} (already exists; use --force to overwrite).")
    else:
        agents_md.write_text(_AGENTS_MD_TEMPLATE, encoding="utf-8")
        print(f"Created {agents_md}")

    if args.with_config:
        cfg_file = target_dir / ".agentlint.toml"
        if cfg_file.exists() and not args.force:
            print(f"Skipped {cfg_file} (already exists; use --force to overwrite).")
        else:
            cfg_file.write_text(_CONFIG_TOML_TEMPLATE, encoding="utf-8")
            print(f"Created {cfg_file}")

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        return _cmd_check(args)
    if args.command == "fix":
        return _cmd_fix(args)
    if args.command == "sync":
        return _cmd_sync(args)
    if args.command == "stats":
        return _cmd_stats(args)
    if args.command == "rules":
        return _cmd_rules(args.rule_id)
    if args.command == "init":
        return _cmd_init(args)
    if args.command == "mcp":
        return run_stdio_server()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
