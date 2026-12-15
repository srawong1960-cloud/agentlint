"""Auto-fix and cross-agent instruction sync utilities for agentlint."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from agentlint.analyzers.frontmatter import parse_yaml_frontmatter
from agentlint.analyzers.security import strip_dangerous_unicode
from agentlint.bootstrap import ensure_ignore_shields
from agentlint.config import load_config
from agentlint.discovery import discover_files
from agentlint.models import DiscoveredFile, FileKind, ScanConfig

SYNC_TARGETS: dict[str, tuple[str, str]] = {
    "claude": (
        "CLAUDE.md",
        "# CLAUDE.md\n\n"
        "All shared repository instructions live in [AGENTS.md](./AGENTS.md).\n"
        "Read and follow `AGENTS.md` before making changes.\n",
    ),
    "gemini": (
        "GEMINI.md",
        "# GEMINI.md\n\n"
        "All shared repository instructions live in [AGENTS.md](./AGENTS.md).\n"
        "Read and follow `AGENTS.md` before making changes.\n",
    ),
    "cursor": (
        ".cursorrules",
        "# Cursor Rules\n\n"
        "Follow all project architecture, commands, and conventions defined in AGENTS.md.\n",
    ),
    "copilot": (
        ".github/copilot-instructions.md",
        "# Copilot Instructions\n\n"
        "Follow all repository instructions, build commands, and conventions in [AGENTS.md](../AGENTS.md).\n",
    ),
}


@dataclass
class FileFixResult:
    file: str
    removed_unicode_chars: int = 0
    added_frontmatter: str | None = None


@dataclass
class FixSummary:
    scanned_files: int = 0
    modified_files: list[FileFixResult] = field(default_factory=list)
    shielded_files: list[tuple[str, int]] = field(default_factory=list)
    dry_run: bool = False

    @property
    def total_removed_chars(self) -> int:
        return sum(item.removed_unicode_chars for item in self.modified_files)

    @property
    def total_frontmatter_added(self) -> int:
        return sum(1 for item in self.modified_files if item.added_frontmatter)


@dataclass
class SyncAction:
    target_key: str
    rel_path: str
    status: str  # "created", "updated", "skipped", "would_create", "would_update"


def _sanitize_skill_name(raw: str) -> str:
    """Normalize a raw directory name to a valid agentskills.io kebab-case identifier."""
    cleaned = re.sub(r"[^a-z0-9-]+", "-", raw.lower())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    cleaned = cleaned[:64].strip("-")
    return cleaned or "custom-skill"


def build_skill_frontmatter(df: DiscoveredFile) -> str:
    """Build a minimal agentskills.io-compliant YAML frontmatter block for SKILL.md."""
    skill_name = _sanitize_skill_name(df.path.parent.name)
    return (
        "---\n"
        f"name: {skill_name}\n"
        f'description: "Instructions and workflows for {skill_name}."\n'
        "---\n\n"
    )


def build_cursor_frontmatter(df: DiscoveredFile) -> str:
    """Build a minimal YAML frontmatter block for Cursor .mdc rules."""
    stem = _sanitize_skill_name(df.path.stem)
    return (
        "---\n"
        f'description: "Scoped workspace rule for {stem}."\n'
        "globs: []\n"
        "alwaysApply: false\n"
        "---\n\n"
    )


def fix_path(
    target: Path,
    dry_run: bool = False,
    shield_env: bool = False,
    fix_frontmatter: bool = False,
    config: ScanConfig | None = None,
    config_path: Path | None = None,
) -> FixSummary:
    """Safely strip dangerous hidden Unicode and optionally stub missing frontmatter or ignore shields."""
    resolved = target.resolve()
    repo_root = resolved.parent if resolved.is_file() else resolved
    if config is None:
        config = load_config(repo_root, explicit_path=config_path)

    discovered = discover_files(resolved, config)
    summary = FixSummary(scanned_files=len(discovered), dry_run=dry_run)

    for df in discovered:
        try:
            original = df.path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        cleaned, removed = strip_dangerous_unicode(original)
        added_frontmatter: str | None = None

        if fix_frontmatter and df.kind in {FileKind.SKILL, FileKind.CURSOR_RULE}:
            fields, _ = parse_yaml_frontmatter(cleaned)
            if fields is None:
                if df.kind == FileKind.SKILL:
                    header = build_skill_frontmatter(df)
                    added_frontmatter = "skill"
                else:
                    header = build_cursor_frontmatter(df)
                    added_frontmatter = "cursor_rule"
                body = cleaned.lstrip("\ufeff\r\n")
                cleaned = f"{header}{body}" if body else header

        if removed > 0 or added_frontmatter is not None:
            if not dry_run:
                df.path.write_text(cleaned, encoding="utf-8")
            summary.modified_files.append(
                FileFixResult(
                    file=df.rel_path,
                    removed_unicode_chars=removed,
                    added_frontmatter=added_frontmatter,
                )
            )

    if shield_env:
        summary.shielded_files = ensure_ignore_shields(repo_root, dry_run=dry_run)

    return summary


def sync_wrappers(
    root: Path,
    targets: list[str],
    dry_run: bool = False,
    force: bool = False,
) -> list[SyncAction]:
    """Generate lightweight wrapper files pointing to AGENTS.md."""
    repo_root = root.resolve()
    canonical = repo_root / "AGENTS.md"
    if not canonical.is_file():
        raise FileNotFoundError(
            f"Canonical AGENTS.md not found in {repo_root}. Run `agentlint init` first."
        )

    actions: list[SyncAction] = []
    for key in targets:
        norm_key = key.strip().lower()
        if norm_key not in SYNC_TARGETS:
            raise ValueError(
                f"Unknown sync target `{key}`. Valid targets: {', '.join(sorted(SYNC_TARGETS))}."
            )
        rel_path, content = SYNC_TARGETS[norm_key]
        dest = repo_root / rel_path
        existed = dest.exists()

        if existed and not force:
            actions.append(SyncAction(target_key=norm_key, rel_path=rel_path, status="skipped"))
            continue

        if dry_run:
            status = "would_update" if existed else "would_create"
            actions.append(SyncAction(target_key=norm_key, rel_path=rel_path, status=status))
            continue

        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        status = "updated" if existed else "created"
        actions.append(SyncAction(target_key=norm_key, rel_path=rel_path, status=status))

    return actions
