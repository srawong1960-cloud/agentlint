"""Auto-fix and cross-agent instruction sync utilities for agentlint."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from agentlint.analyzers.security import strip_dangerous_unicode
from agentlint.bootstrap import ensure_ignore_shields
from agentlint.config import load_config
from agentlint.discovery import discover_files
from agentlint.models import ScanConfig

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


@dataclass
class FixSummary:
    scanned_files: int = 0
    modified_files: list[FileFixResult] = field(default_factory=list)
    shielded_files: list[tuple[str, int]] = field(default_factory=list)
    dry_run: bool = False

    @property
    def total_removed_chars(self) -> int:
        return sum(item.removed_unicode_chars for item in self.modified_files)


@dataclass
class SyncAction:
    target_key: str
    rel_path: str
    status: str  # "created", "updated", "skipped", "would_create", "would_update"


def fix_path(
    target: Path,
    dry_run: bool = False,
    shield_env: bool = False,
    config: ScanConfig | None = None,
    config_path: Path | None = None,
) -> FixSummary:
    """Safely strip dangerous hidden/bidi/tag Unicode characters from agent files."""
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
        if removed > 0:
            if not dry_run:
                df.path.write_text(cleaned, encoding="utf-8")
            summary.modified_files.append(
                FileFixResult(file=df.rel_path, removed_unicode_chars=removed)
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
