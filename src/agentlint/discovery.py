"""Discover AI coding agent instruction files, skills, rules, and MCP/Codex/Claude configs."""

from __future__ import annotations

import os
from pathlib import Path

from agentlint.models import DiscoveredFile, FileKind, ScanConfig

EXACT_INSTRUCTION_FILES: dict[str, tuple[FileKind, str]] = {
    "AGENTS.md": (FileKind.INSTRUCTION, "codex/agents"),
    "AGENTS.override.md": (FileKind.INSTRUCTION, "codex/agents"),
    "CLAUDE.md": (FileKind.INSTRUCTION, "claude-code"),
    "CLAUDE.local.md": (FileKind.INSTRUCTION, "claude-code"),
    "GEMINI.md": (FileKind.INSTRUCTION, "gemini"),
    ".cursorrules": (FileKind.INSTRUCTION, "cursor"),
    ".windsurfrules": (FileKind.INSTRUCTION, "windsurf"),
    ".clinerules": (FileKind.INSTRUCTION, "cline"),
    "SKILL.md": (FileKind.SKILL, "agent-skill"),
}

MCP_JSON_FILENAMES: set[str] = {
    "mcp.json",
    ".mcp.json",
    "mcp_config.json",
}


def classify_file(path: Path, rel_posix: str) -> tuple[FileKind, str] | None:
    """Return (FileKind, agent_family) if the file is an agent config/instruction."""
    name = path.name
    lower_rel = rel_posix.lower()

    if name in EXACT_INSTRUCTION_FILES:
        return EXACT_INSTRUCTION_FILES[name]

    if lower_rel == ".github/copilot-instructions.md" or lower_rel.endswith(
        "/.github/copilot-instructions.md"
    ):
        return (FileKind.INSTRUCTION, "github-copilot")

    if (
        ".github/instructions/" in lower_rel
        or lower_rel.startswith(".github/instructions/")
    ) and lower_rel.endswith(".instructions.md"):
        return (FileKind.INSTRUCTION, "github-copilot")

    if ".cursor/rules/" in lower_rel or lower_rel.startswith(".cursor/rules/"):
        if path.suffix.lower() == ".mdc":
            return (FileKind.CURSOR_RULE, "cursor")
        if path.suffix.lower() == ".md":
            return (FileKind.INSTRUCTION, "cursor")

    if lower_rel.endswith(".codex/config.toml") or lower_rel == ".codex/config.toml":
        return (FileKind.CODEX_CONFIG, "codex")

    if (
        lower_rel == ".claude/settings.json"
        or lower_rel.endswith("/.claude/settings.json")
        or lower_rel == ".claude/settings.local.json"
        or lower_rel.endswith("/.claude/settings.local.json")
    ):
        return (FileKind.CLAUDE_SETTINGS, "claude-code")

    if name in MCP_JSON_FILENAMES:
        return (FileKind.MCP_CONFIG, "mcp")

    if lower_rel.endswith(".cursor/mcp.json") or lower_rel.endswith(".vscode/mcp.json"):
        return (FileKind.MCP_CONFIG, "mcp")

    return None


def _is_ignored(rel_posix: str, name: str, ignore_entries: list[str]) -> bool:
    for entry in ignore_entries:
        norm = entry.replace("\\", "/").strip("/")
        if not norm:
            continue
        if name == norm or rel_posix == norm or rel_posix.startswith(norm + "/"):
            return True
    return False


def discover_files(target: Path, config: ScanConfig) -> list[DiscoveredFile]:
    """Walk target file or directory and return sorted discovered agent files."""
    target = target.resolve()
    discovered: list[DiscoveredFile] = []

    if target.is_file():
        rel_posix = target.name
        classification = classify_file(target, target.as_posix())
        if classification is None:
            suffix = target.suffix.lower()
            if suffix == ".json":
                classification = (FileKind.MCP_CONFIG, "mcp")
            elif suffix == ".toml":
                classification = (FileKind.CODEX_CONFIG, "codex")
            elif suffix == ".mdc":
                classification = (FileKind.CURSOR_RULE, "cursor")
            else:
                classification = (FileKind.INSTRUCTION, "custom")
        kind, family = classification
        discovered.append(
            DiscoveredFile(
                path=target,
                rel_path=rel_posix,
                kind=kind,
                agent_family=family,
            )
        )
        return discovered

    for dirpath, dirnames, filenames in os.walk(target):
        current_dir = Path(dirpath)
        kept_dirs: list[str] = []
        for d in sorted(dirnames):
            rel_dir = (current_dir / d).relative_to(target).as_posix()
            if not _is_ignored(rel_dir, d, config.ignore_paths):
                kept_dirs.append(d)
        dirnames[:] = kept_dirs

        for filename in sorted(filenames):
            full_path = current_dir / filename
            rel_posix = full_path.relative_to(target).as_posix()
            if _is_ignored(rel_posix, filename, config.ignore_paths):
                continue
            classification = classify_file(full_path, rel_posix)
            if classification is not None:
                kind, family = classification
                discovered.append(
                    DiscoveredFile(
                        path=full_path,
                        rel_path=rel_posix,
                        kind=kind,
                        agent_family=family,
                    )
                )

    discovered.sort(key=lambda f: f.rel_path)
    return discovered
