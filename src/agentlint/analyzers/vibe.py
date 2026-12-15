"""Vibe-coding workspace hygiene analyzer (VIB001-VIB003)."""

from __future__ import annotations

import fnmatch
import json
import re
from pathlib import Path

from agentlint.models import DiscoveredFile, FileKind, Finding, ScanConfig, Severity

SAFE_ENV_TEMPLATES: set[str] = {
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
    ".env.test",
}

SENSITIVE_EXACT_NAMES: set[str] = {
    ".env",
    "id_rsa",
    "id_ed25519",
    ".npmrc",
    ".pypirc",
}

_SENSITIVE_EXTENSIONS = (".pem", ".key")

_ROOT_INSTRUCTION_NAMES = {
    "AGENTS.md",
    "AGENTS.override.md",
    "CLAUDE.md",
    "CLAUDE.local.md",
    "GEMINI.md",
    ".cursorrules",
}

_SCRIPT_RUN_RE = re.compile(r"\b(?:npm|pnpm|yarn|bun)\s+run\s+([A-Za-z0-9_:-]+)\b")
_SHORT_SCRIPT_RE = re.compile(r"\b(?:pnpm|yarn)\s+([A-Za-z0-9_:-]+)\b")

_BUILTIN_PM_SUBCOMMANDS: set[str] = {
    "install",
    "i",
    "ci",
    "add",
    "remove",
    "rm",
    "dlx",
    "exec",
    "init",
    "run",
    "create",
    "upgrade",
    "update",
    "up",
    "audit",
    "outdated",
    "publish",
    "login",
    "whoami",
    "version",
    "help",
    "why",
    "list",
    "ls",
    "pack",
    "link",
    "unlink",
    "config",
    "cache",
    "store",
    "env",
    "patch",
    "dedupe",
    "prune",
    "set",
    "get",
    "info",
    "view",
    "search",
    "doctor",
}


def _is_sensitive_filename(name: str) -> bool:
    low = name.lower()
    if low in SAFE_ENV_TEMPLATES:
        return False
    if low in SENSITIVE_EXACT_NAMES:
        return True
    if low.startswith(".env."):
        return True
    if low.endswith(_SENSITIVE_EXTENSIONS):
        return True
    return False


def _is_ignored_dir(name: str, ignore_paths: list[str]) -> bool:
    for entry in ignore_paths:
        norm = entry.strip("/").replace("\\", "/")
        if name == norm:
            return True
    return False


def find_sensitive_files(repo_root: Path, ignore_paths: list[str]) -> list[str]:
    """Inspect repo root and immediate subdirectories for unshielded secret files."""
    if not repo_root.is_dir():
        return []

    found: list[str] = []
    try:
        entries = sorted(repo_root.iterdir(), key=lambda p: p.name)
    except OSError:
        return []

    for entry in entries:
        if entry.is_file():
            if _is_sensitive_filename(entry.name):
                found.append(entry.name)
        elif entry.is_dir():
            if _is_ignored_dir(entry.name, ignore_paths):
                continue
            try:
                sub_entries = sorted(entry.iterdir(), key=lambda p: p.name)
            except OSError:
                continue
            for sub in sub_entries:
                if sub.is_file() and _is_sensitive_filename(sub.name):
                    found.append(f"{entry.name}/{sub.name}")

    return sorted(found)


def _match_pattern(rel_posix: str, basename: str, pattern: str) -> bool:
    anchored = pattern.startswith("/")
    clean = pattern.lstrip("/")
    dir_only = clean.endswith("/")
    clean = clean.rstrip("/")
    if not clean:
        return False

    if dir_only:
        parts = rel_posix.split("/")[:-1]
        return any(fnmatch.fnmatch(p, clean) for p in parts)

    if anchored or "/" in clean:
        return fnmatch.fnmatch(rel_posix, clean)
    return fnmatch.fnmatch(basename, clean) or fnmatch.fnmatch(rel_posix, clean)


def is_covered_by_ignore_file(rel_posix: str, ignore_file: Path) -> bool:
    """Return True if rel_posix is ignored by ignore_file (with ! negation support)."""
    if not ignore_file.is_file():
        return False

    try:
        lines = ignore_file.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False

    basename = rel_posix.rsplit("/", 1)[-1]
    ignored = False
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        negated = line.startswith("!")
        pat = line[1:].strip() if negated else line
        if _match_pattern(rel_posix, basename, pat):
            ignored = not negated
    return ignored


def _load_package_scripts(repo_root: Path) -> set[str] | None:
    pkg_json = repo_root / "package.json"
    if not pkg_json.is_file():
        return None
    try:
        data = json.loads(pkg_json.read_text(encoding="utf-8", errors="replace"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    scripts = data.get("scripts")
    if not isinstance(scripts, dict):
        return None
    return {str(k) for k in scripts.keys()}


def analyze_vibe_workspace(
    repo_root: Path,
    files: list[DiscoveredFile],
    contents: dict[str, str],
    config: ScanConfig,
) -> list[Finding]:
    """Run workspace-level Vibe-Coding hygiene checks (VIB001-VIB003)."""
    findings: list[Finding] = []

    sensitive_files = find_sensitive_files(repo_root, config.ignore_paths)
    if sensitive_files:
        gitignore = repo_root / ".gitignore"
        for rel_file in sensitive_files:
            if not is_covered_by_ignore_file(rel_file, gitignore):
                findings.append(
                    Finding(
                        rule_id="VIB001",
                        severity=Severity.ERROR,
                        file=rel_file,
                        message=(
                            f"Sensitive file `{rel_file}` is not excluded by `.gitignore`."
                        ),
                        hint="Run `agentlint fix --shield-env` to protect `.env` and key files.",
                    )
                )

        cursorignore = repo_root / ".cursorignore"
        claudeignore = repo_root / ".claudeignore"
        unshielded = [
            f
            for f in sensitive_files
            if not (
                is_covered_by_ignore_file(f, cursorignore)
                or is_covered_by_ignore_file(f, claudeignore)
            )
        ]
        if unshielded:
            sample = ", ".join(f"`{f}`" for f in unshielded[:3])
            findings.append(
                Finding(
                    rule_id="VIB002",
                    severity=Severity.WARNING,
                    file=unshielded[0],
                    message=(
                        f"Sensitive file(s) ({sample}) are not shielded by `.cursorignore` or `.claudeignore`."
                    ),
                    hint="Run `agentlint fix --shield-env` or `agentlint init --smart` to block AI secret indexing.",
                )
            )

    scripts = _load_package_scripts(repo_root)
    if scripts is not None:
        for df in files:
            if (
                df.kind != FileKind.INSTRUCTION
                or "/" in df.rel_path
                or df.path.name not in _ROOT_INSTRUCTION_NAMES
            ):
                continue
            text = contents.get(df.rel_path, "")
            for lineno, line in enumerate(text.splitlines(), start=1):
                seen_on_line: set[str] = set()
                for regex in (_SCRIPT_RUN_RE, _SHORT_SCRIPT_RE):
                    for m in regex.finditer(line):
                        script_name = m.group(1)
                        if (
                            script_name in _BUILTIN_PM_SUBCOMMANDS
                            or script_name in scripts
                            or script_name in seen_on_line
                            or script_name.startswith("-")
                        ):
                            continue
                        seen_on_line.add(script_name)
                        findings.append(
                            Finding(
                                rule_id="VIB003",
                                severity=Severity.WARNING,
                                file=df.rel_path,
                                line=lineno,
                                column=m.start(1) + 1,
                                message=(
                                    f"Instruction references script `{script_name}`, which does not exist in `package.json`."
                                ),
                                hint="Update the command in your instruction file or add the script to `package.json`.",
                            )
                        )

    return findings
