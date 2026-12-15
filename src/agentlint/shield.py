"""One-command local Git pre-commit shield manager (pure stdlib, zero subprocess)."""

from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

SHIELD_MARKER = "# managed-by: agentlint-shield"

_HOOK_SCRIPT = (
    "#!/bin/sh\n"
    f"{SHIELD_MARKER}\n"
    "if command -v agentlint >/dev/null 2>&1; then\n"
    "  agentlint check . --fail-on error\n"
    "elif command -v python3 >/dev/null 2>&1; then\n"
    "  python3 -m agentlint check . --fail-on error\n"
    "else\n"
    "  python -m agentlint check . --fail-on error\n"
    "fi\n"
)


@dataclass
class ShieldStatus:
    is_git_repo: bool
    hook_path: Path | None
    state: str  # "installed", "not_installed", "custom_hook", "not_a_git_repo"


def _resolve_hooks_dir(root: Path) -> Path | None:
    git_entry = root.resolve() / ".git"
    if not git_entry.exists():
        return None
    if git_entry.is_dir():
        return git_entry / "hooks"
    return None


def shield_status(root: Path) -> ShieldStatus:
    """Return the current pre-commit shield status for root."""
    hooks_dir = _resolve_hooks_dir(root)
    if hooks_dir is None:
        return ShieldStatus(is_git_repo=False, hook_path=None, state="not_a_git_repo")

    hook_path = hooks_dir / "pre-commit"
    if not hook_path.is_file():
        return ShieldStatus(is_git_repo=True, hook_path=hook_path, state="not_installed")

    try:
        content = hook_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ShieldStatus(is_git_repo=True, hook_path=hook_path, state="custom_hook")

    state = "installed" if SHIELD_MARKER in content else "custom_hook"
    return ShieldStatus(is_git_repo=True, hook_path=hook_path, state=state)


def install_shield(root: Path, force: bool = False) -> ShieldStatus:
    """Install the agentlint pre-commit hook safely (POSIX LF + executable bit)."""
    status = shield_status(root)
    if not status.is_git_repo or status.hook_path is None:
        raise FileNotFoundError(
            f"Not a Git repository: {root.resolve()}. Run `git init` first."
        )

    if status.state == "custom_hook" and not force:
        raise FileExistsError(
            f"Existing unmanaged pre-commit hook found at {status.hook_path}. "
            "Pass --force to overwrite."
        )

    status.hook_path.parent.mkdir(parents=True, exist_ok=True)
    with status.hook_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(_HOOK_SCRIPT)

    try:
        current_mode = status.hook_path.stat().st_mode
        os.chmod(
            status.hook_path,
            current_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH,
        )
    except OSError:
        pass

    return ShieldStatus(
        is_git_repo=True, hook_path=status.hook_path, state="installed"
    )


def uninstall_shield(root: Path) -> ShieldStatus:
    """Remove the agentlint pre-commit hook only if managed by agentlint."""
    status = shield_status(root)
    if not status.is_git_repo or status.hook_path is None:
        raise FileNotFoundError(f"Not a Git repository: {root.resolve()}.")

    if status.state == "custom_hook":
        raise PermissionError(
            f"Refusing to delete unmanaged custom hook at {status.hook_path}."
        )

    if status.state == "installed" and status.hook_path.is_file():
        status.hook_path.unlink()

    return ShieldStatus(
        is_git_repo=True, hook_path=status.hook_path, state="not_installed"
    )
